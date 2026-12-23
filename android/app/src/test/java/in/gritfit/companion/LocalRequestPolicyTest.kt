package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class LocalRequestPolicyTest {
    @Test fun normalUiRoutesStayLocalAndCannotForgeDeviceEvidence() {
        assertTrue(LocalRequestPolicy.allowed("/state","GET",false))
        assertTrue(LocalRequestPolicy.allowed("/commitment","POST",false))
        assertFalse(LocalRequestPolicy.allowed("/device/sync","POST",false))
        assertTrue(LocalRequestPolicy.allowed("/device/sync","POST",true))
        listOf("https://example.org/state", "//example.org", "/../private", "/state?native=true", "/voice#file").forEach {
            assertFalse(it, LocalRequestPolicy.allowed(it,"GET",false))
        }
        assertFalse(LocalRequestPolicy.allowed("/state","PUT",false))
    }
}
