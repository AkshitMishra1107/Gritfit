package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class VoiceRequestPolicyTest {
    @Test fun stopWhileServiceInitializesInvalidatesPendingSpeech() {
        val requests=VoiceRequestPolicy()
        val queued=requests.next()
        assertTrue(requests.current(queued))
        requests.next() // Stop, audio-focus loss or activity pause.
        assertFalse(requests.current(queued))
    }
    @Test fun lateRecognitionResultCannotReplaceANewerRequest() {
        val requests=VoiceRequestPolicy()
        val cancelled=requests.next()
        requests.next()
        val active=requests.next()
        assertFalse(requests.current(cancelled))
        assertTrue(requests.current(active))
    }
}
