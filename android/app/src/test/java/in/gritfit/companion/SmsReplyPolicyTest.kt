package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class SmsReplyPolicyTest {
    @Test fun onlyExactNewFriendCommandsAreEligible() {
        assertEquals("GFIT JOIN A0B1C2",SmsReplyPolicy.command("gfit join a0b1c2"))
        assertEquals("GFIT STOP ABC123",SmsReplyPolicy.command("gfit stop abc123"))
        assertEquals("GFIT DONE ABC123",SmsReplyPolicy.command("gfit done abc123"))
        assertEquals("GFIT CLOSE ABC123",SmsReplyPolicy.command(" GFIT CLOSE ABC123 "))
        listOf("Your OTP is 123456","Please GFIT JOIN A0B1C2","GFIT JOIN ABC123 and something else","GFIT PAY ABC123","GFIT JOIN 1234567").forEach { assertNull(it,SmsReplyPolicy.command(it)) }
    }
    @Test fun recipientMatchingNeverFallsBackToLastDigits() {
        assertTrue(SmsReplyPolicy.samePhone("+911234567890","911234567890"))
        assertTrue(SmsReplyPolicy.samePhone("00911234567890","+911234567890"))
        assertFalse(SmsReplyPolicy.samePhone("+441234567890","+911234567890"))
        assertFalse(SmsReplyPolicy.samePhone("1234567890","+911234567890"))
        assertFalse(SmsReplyPolicy.samePhone("",""))
    }
}
