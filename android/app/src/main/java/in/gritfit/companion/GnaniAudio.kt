package `in`.gritfit.companion

import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.sqrt

/** Validates provider WAVs and measures PCM; no constant or fabricated mouth movement. */
object GnaniAudio {
    data class Pcm(val samples:ByteArray,val sampleRate:Int,val channels:Int) {
        val frames get()=samples.size/(2*channels)
        fun level(frame:Int):Double {
            val first=(frame.coerceAtLeast(0)*channels).coerceAtMost(samples.size/2)
            val end=(first+sampleRate*channels/25).coerceAtMost(samples.size/2)
            if(first>=end)return 0.0
            var sum=0.0
            for(i in first until end) { val n=((samples[2*i].toInt() and 255) or (samples[2*i+1].toInt() shl 8)).toShort().toDouble()/32768;sum+=n*n }
            return (sqrt(sum/(end-first))*4).coerceIn(0.0,1.0)
        }
        fun wipe() { samples.fill(0) }
    }
    fun wav(bytes:ByteArray):Pcm {
        require(bytes.size in 44..8_000_000 && String(bytes,0,4,Charsets.US_ASCII)=="RIFF" && String(bytes,8,4,Charsets.US_ASCII)=="WAVE"){"Gnani did not return a supported WAV recording."}
        val buffer=ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        var offset=12;var rate=0;var channels=0;var start=-1;var size=0
        while(offset<=bytes.size-8) {
            val id=String(bytes,offset,4,Charsets.US_ASCII);val length=buffer.getInt(offset+4)
            require(length>=0 && length<=bytes.size-offset-8){"The Gnani audio file is incomplete."}
            if(id=="fmt ") {
                require(length>=16 && buffer.getShort(offset+8).toInt()==1 && buffer.getShort(offset+22).toInt()==16){"The Gnani audio encoding is unsupported."}
                channels=buffer.getShort(offset+10).toInt();rate=buffer.getInt(offset+12)
                require(channels in 1..2 && rate in 8000..48000){"The Gnani audio format is unsupported."}
            }
            if(id=="data") { start=offset+8;size=length }
            offset+=8+length+(length and 1)
        }
        require(start>=0 && rate>0 && channels>0 && size>0 && size%(2*channels)==0 && size.toLong()<=rate.toLong()*channels*2*120){"The Gnani audio exceeds this phone's playback limit."}
        return Pcm(bytes.copyOfRange(start,start+size),rate,channels)
    }
    fun wavHeader(pcm:ByteArray,sampleRate:Int=16000):ByteArray {
        require(sampleRate==16000 && pcm.size in 2..(sampleRate*2*GnaniPolicy.RECORD_SECONDS) && pcm.size%2==0)
        val buffer=ByteBuffer.allocate(44+pcm.size).order(ByteOrder.LITTLE_ENDIAN)
        buffer.put("RIFF".toByteArray(Charsets.US_ASCII)).putInt(36+pcm.size).put("WAVEfmt ".toByteArray(Charsets.US_ASCII))
            .putInt(16).putShort(1).putShort(1).putInt(sampleRate).putInt(sampleRate*2).putShort(2).putShort(16)
            .put("data".toByteArray(Charsets.US_ASCII)).putInt(pcm.size).put(pcm)
        return buffer.array()
    }
}
