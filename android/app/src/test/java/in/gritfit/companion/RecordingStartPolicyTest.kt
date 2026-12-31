package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class RecordingStartPolicyTest {
    @Test fun recordingConstructionFailureReleasesAcquiredFocus() {
        var abandoned=0
        assertThrows(IllegalStateException::class.java) {
            RecordingStartPolicy.start<Any>({true},{error("Unsupported sample rate")},{},{},{abandoned++})
        }
        assertEquals(1,abandoned)
    }

    @Test fun failedRecordingStartReleasesPartialResourceAndFocusDespiteCleanupFailure() {
        var released=0
        var abandoned=0
        val failure=IllegalStateException("Recording failed")
        val caught=assertThrows(IllegalStateException::class.java) {
            RecordingStartPolicy.start({true},{Any()},{throw failure},{released++;error("Release failed")},{abandoned++})
        }
        assertSame(failure,caught)
        assertEquals(1,released)
        assertEquals(1,abandoned)
    }

    @Test fun deniedFocusDoesNotBuildRecorderAndSuccessfulStartKeepsOwnership() {
        var built=0
        var released=0
        var abandoned=0
        assertThrows(IllegalStateException::class.java) {
            RecordingStartPolicy.start({false},{built++;Any()},{},{released++},{abandoned++})
        }
        assertEquals(0,built)
        assertEquals(0,abandoned)
        val resource=Any()
        assertSame(resource,RecordingStartPolicy.start({true},{resource},{},{released++},{abandoned++}))
        assertEquals(0,released)
        assertEquals(0,abandoned)
    }
}
