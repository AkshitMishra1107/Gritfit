package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class ReminderVoicePolicyTest {
    @Test fun opaqueOfflineVoiceIdsRemainUsableAndMissingPreferenceFallsBack() {
        val voices=listOf("en-in-x-ene-local","en-in-x-end-local")
        assertEquals("en-in-x-end-local",ReminderVoicePolicy.choose(voices,"","female"))
        assertEquals("en-in-x-ene-local",ReminderVoicePolicy.choose(voices,"en-in-x-ene-local","male"))
        assertEquals("en-in-x-end-local",ReminderVoicePolicy.choose(voices,"uninstalled-voice","female"))
        assertEquals("male-local",ReminderVoicePolicy.choose(listOf("female-local","male-local"),"","male"))
        assertNull(ReminderVoicePolicy.choose(emptyList(),"","female"))
    }
    @Test fun lockedSilentOrDndPhoneCannotSpeakReminder() {
        assertTrue(ReminderVoicePolicy.maySpeak(true,true,true))
        for(missing in 0..2) {
            val values=BooleanArray(3){it!=missing}
            assertFalse(ReminderVoicePolicy.maySpeak(values[0],values[1],values[2]))
        }
    }
}
