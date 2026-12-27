package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class GnaniAudioTest {
    @Test fun pcmHeaderRoundTripsAndLevelComesFromActualSamples() {
        val samples=ByteArray(3200)
        val silent=GnaniAudio.wav(GnaniAudio.wavHeader(samples))
        assertEquals(0.0,silent.level(0),0.0)
        for(i in samples.indices step 2){samples[i]=0;samples[i+1]=32}
        val audible=GnaniAudio.wav(GnaniAudio.wavHeader(samples))
        assertTrue(audible.level(0)>0.5)
        assertEquals(16000,audible.sampleRate)
        assertEquals(1600,audible.frames)
        audible.wipe();assertEquals(0.0,audible.level(0),0.0)
    }
    @Test fun malformedCompressedAndOverlongAudioCannotReachPlayback() {
        assertThrows(IllegalArgumentException::class.java){GnaniAudio.wav(ByteArray(44))}
        val compressed=GnaniAudio.wavHeader(ByteArray(3200)).also { it[20]=3 }
        assertThrows(IllegalArgumentException::class.java){GnaniAudio.wav(compressed)}
        val broken=GnaniAudio.wavHeader(ByteArray(3200)).copyOf(50)
        assertThrows(IllegalArgumentException::class.java){GnaniAudio.wav(broken)}
        assertThrows(IllegalArgumentException::class.java){GnaniAudio.wavHeader(ByteArray(16000*2*26))}
    }
}
