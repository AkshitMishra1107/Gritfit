package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class GnaniPolicyTest {
    @Test fun allAuditionedVoicesHaveIndependentGenderAndDeliveryMappings() {
        assertEquals("Poorvi",GnaniPolicy.voice("female","warm"))
        assertEquals("Trupti",GnaniPolicy.voice("female","energetic"))
        assertEquals("Shlok",GnaniPolicy.voice("male","warm"))
        assertEquals("Pranav",GnaniPolicy.voice("male","energetic"))
        assertThrows(IllegalArgumentException::class.java){GnaniPolicy.voice("system","warm")}
    }
    @Test fun quotasAreReservedBeforeRequestsAndNeverOverflow() {
        assertTrue(GnaniPolicy.fits(59,1,60))
        assertFalse(GnaniPolicy.fits(60,1,60))
        assertTrue(GnaniPolicy.fits(7616,384,8000))
        assertFalse(GnaniPolicy.fits(7617,384,8000))
        assertFalse(GnaniPolicy.fits(Int.MAX_VALUE,1,60))
        assertFalse(GnaniPolicy.fits(0,-1,60))
    }
    @Test fun authCreditAndQuotaErrorsRequireExplicitReconnect() {
        listOf(401,402,403,429).forEach { assertTrue(GnaniPolicy.blocks(it)) }
        listOf(200,400,500,504).forEach { assertFalse(GnaniPolicy.blocks(it)) }
    }
    @Test fun settingClockBackCannotResetTheDailyReservations() {
        assertFalse(GnaniPolicy.dayMayReset("2026-12-02","2026-12-02"))
        assertFalse(GnaniPolicy.dayMayReset("2026-12-02","2026-12-01"))
        assertTrue(GnaniPolicy.dayMayReset("2026-12-02","2026-12-03"))
        assertTrue(GnaniPolicy.dayMayReset("","2026-12-02"))
    }
}
