package `in`.gritfit.companion

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.util.concurrent.Executors
import kotlin.math.sqrt

/** Push-to-talk PCM capture, bounded to 25 seconds and never written to disk. */
internal class GnaniRecorder(private val context:Context,private val event:(JSONObject)->Unit,private val ready:(ByteArray,Int,Long)->Unit) {
    private class Capture(val audio:AudioRecord,val token:Long) { @Volatile var stopped=false;@Volatile var submit=true }
    private val executor=Executors.newSingleThreadExecutor()
    private val handler=Handler(Looper.getMainLooper())
    private val audioManager=context.getSystemService(AudioManager::class.java)
    private val focus=AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT)
        .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
        .setOnAudioFocusChangeListener({ if(it<0)stop(false) },handler).build()
    @Volatile private var capture:Capture?=null

    @SuppressLint("MissingPermission")
    @Synchronized fun start(token:Long) {
        check(capture==null){"Finish the current recording first."}
        check(context.checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED){"Microphone permission is required for talking."}
        val audio=RecordingStartPolicy.start(
            acquire={audioManager.requestAudioFocus(focus)==AudioManager.AUDIOFOCUS_REQUEST_GRANTED},
            create={
                val minimum=AudioRecord.getMinBufferSize(16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT)
                check(minimum>0){"This phone cannot record at the required sample rate."}
                AudioRecord.Builder().setAudioSource(MediaRecorder.AudioSource.VOICE_RECOGNITION)
            .setAudioFormat(AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(16000).setChannelMask(AudioFormat.CHANNEL_IN_MONO).build())
                    .setBufferSizeInBytes(maxOf(minimum,6400)).build()
            },
            begin={record ->
                check(record.state==AudioRecord.STATE_INITIALIZED){"The microphone could not start."}
                record.startRecording()
                check(record.recordingState==AudioRecord.RECORDSTATE_RECORDING){"The microphone did not begin recording."}
            },release={it.release()},abandon={audioManager.abandonAudioFocusRequest(focus)})
        val current=Capture(audio,token)
        capture=current
        event(JSONObject().put("status","listening").put("provider","gnani").put("source","stt").put("maximum_seconds",GnaniPolicy.RECORD_SECONDS))
        executor.execute {
            val pcm=ByteArray(16000*2*GnaniPolicy.RECORD_SECONDS)
            val block=ShortArray(1280);var total=0;var failed=false
            try {
                while(!current.stopped && total<pcm.size) {
                    val n=audio.read(block,0,minOf(block.size,(pcm.size-total)/2),AudioRecord.READ_BLOCKING)
                    if(n<=0) { if(!current.stopped)failed=true;break }
                    var square=0.0
                    for(i in 0 until n) { val value=block[i].toInt();pcm[total++]=value.toByte();pcm[total++]=(value shr 8).toByte();square+=(value/32768.0)*(value/32768.0) }
                    if(capture===current && !current.stopped)event(JSONObject().put("status","input_level").put("provider","gnani").put("source","stt").put("level",(sqrt(square/n)*4).coerceIn(0.0,1.0)))
                }
            } catch(_:Exception) { failed=true }
            finally { block.fill(0);runCatching { audio.stop() };audio.release();audioManager.abandonAudioFocusRequest(focus) }
            synchronized(this) { if(capture===current)capture=null }
            try {
                if(current.submit && !failed && total>=3200) {
                    val used=pcm.copyOf(total)
                    try { ready(GnaniAudio.wavHeader(used),maxOf(1,(total+31999)/32000),current.token) } finally { used.fill(0) }
                } else if(current.submit && failed)event(JSONObject().put("status","error").put("provider","gnani").put("error","The microphone recording could not finish. Try again or type your message."))
                else if(current.submit)event(JSONObject().put("status","stopped").put("provider","gnani"))
            } finally { pcm.fill(0) }
        }
    }
    @Synchronized fun stop(submit:Boolean) {
        val current=capture ?: return
        current.submit=submit;current.stopped=true
        runCatching { current.audio.stop() }
    }
    fun close() { stop(false);executor.shutdown();audioManager.abandonAudioFocusRequest(focus) }
}
