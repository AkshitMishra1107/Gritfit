package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class AudioUploadPolicyTest {
    @Test fun backupsAreBoundedUserSelectedJsonFiles() {
        assertTrue(AudioUploadPolicy.acceptsBackup("content","application/json","gritfit-backup.json",1000L,123,456))
        assertTrue(AudioUploadPolicy.acceptsBackup("content","application/octet-stream","backup.JSON",null,123,456))
        assertFalse(AudioUploadPolicy.acceptsBackup("file","application/json","backup.json",1000L,123,456))
        assertFalse(AudioUploadPolicy.acceptsBackup("content","application/json","backup.txt",1000L,123,456))
        assertFalse(AudioUploadPolicy.acceptsBackup("content","application/json","backup.json",8_388_609L,123,456))
        assertFalse(AudioUploadPolicy.acceptsBackup("content","application/json","backup.json",1000L,456,456))
    }
    @Test fun onlyUserChosenExternalAudioIsAccepted() {
        assertTrue(AudioUploadPolicy.accepts("content", "audio/3gpp", 1000L, 123, 456))
        assertTrue(AudioUploadPolicy.accepts("content", "audio/amr", null, 123, 456))
        assertTrue(AudioUploadPolicy.accepts("content", "audio/wav; codecs=pcm", 2_000_000L, 123, 456))
        assertFalse(AudioUploadPolicy.accepts("file", "audio/wav", 1000L, 123, 456))
        assertFalse(AudioUploadPolicy.accepts("content", "audio/wav", 1000L, 456, 456))
        assertFalse(AudioUploadPolicy.accepts("content", "audio/wav", 1000L, null, 456))
        assertFalse(AudioUploadPolicy.accepts("content", "text/plain", 1000L, 123, 456))
        assertFalse(AudioUploadPolicy.accepts("content", "audio/wav", 2_000_001L, 123, 456))
        assertFalse(AudioUploadPolicy.accepts("content", "audio/wav", 0L, 123, 456))
    }
}
