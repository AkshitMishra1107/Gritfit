package `in`.gritfit.companion
import org.junit.Assert.*
import org.junit.Test
class SmsPartsPolicyTest {
    @Test fun partialDeliveryNeverMeansDelivered(){
        assertEquals("unknown",SmsPartsPolicy.aggregate(listOf(true,null),listOf(null,null)))
        assertEquals("sent",SmsPartsPolicy.aggregate(listOf(true,true),listOf(true,null)))
        assertEquals("delivered",SmsPartsPolicy.aggregate(listOf(true,true),listOf(true,true)))
        assertEquals("failed",SmsPartsPolicy.aggregate(listOf(true,false),listOf(true,null)))
        assertEquals("unknown",SmsPartsPolicy.aggregate(emptyList(),emptyList()))
    }
    @Test fun sixPartsAndLateDeliveryFailuresAreHandled() {
        assertEquals("sent",SmsPartsPolicy.aggregate(List(6){true},List(6){null}))
        assertEquals("failed",SmsPartsPolicy.aggregate(List(6){true},List(6){it!=5}))
        assertEquals("unknown",SmsPartsPolicy.aggregate(List(7){true},List(7){true}))
        assertEquals("unknown",SmsPartsPolicy.aggregate(listOf(true),emptyList()))
    }
    @Test fun duplicateSuccessNeverErasesFailure() {
        assertTrue(SmsPartsPolicy.merge(null,true))
        assertFalse(SmsPartsPolicy.merge(null,false))
        assertFalse(SmsPartsPolicy.merge(false,true))
        assertFalse(SmsPartsPolicy.merge(true,false))
    }
}
