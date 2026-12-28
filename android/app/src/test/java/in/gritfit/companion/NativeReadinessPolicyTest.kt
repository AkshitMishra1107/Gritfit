package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class NativeReadinessPolicyTest {
    @Test fun captiveOrUnvalidatedNetworkIsNotReportedConnected() {
        assertEquals("offline",NativeReadinessPolicy.network(false,true,true))
        assertEquals("unvalidated",NativeReadinessPolicy.network(true,true,false))
        assertEquals("unvalidated",NativeReadinessPolicy.network(true,false,true))
        assertEquals("connected",NativeReadinessPolicy.network(true,true,true))
    }
    @Test fun uninitializedVoiceIsUnknownRatherThanMissing() {
        assertEquals("not_checked",NativeReadinessPolicy.offlineVoice(false,0))
        assertEquals("unavailable",NativeReadinessPolicy.offlineVoice(true,0))
        assertEquals("available",NativeReadinessPolicy.offlineVoice(true,1))
    }
    @Test fun localReservationsCannotBecomeNegativeOrWrapAround() {
        assertEquals(4,NativeReadinessPolicy.remaining(10,6))
        assertEquals(0,NativeReadinessPolicy.remaining(6,10))
        assertEquals(0,NativeReadinessPolicy.remaining(-1,1))
        assertEquals(Int.MAX_VALUE,NativeReadinessPolicy.remaining(Int.MAX_VALUE,-1))
    }
    @Test fun everySMSPrerequisiteIsIndependentAndNecessary() {
        assertTrue(NativeReadinessPolicy.smsReady(true,true,true,true,true,true))
        for(missing in 0..5) {
            val conditions=BooleanArray(6){it!=missing}
            assertFalse("Missing prerequisite $missing",NativeReadinessPolicy.smsReady(
                conditions[0],conditions[1],conditions[2],conditions[3],conditions[4],conditions[5]))
        }
    }
}
