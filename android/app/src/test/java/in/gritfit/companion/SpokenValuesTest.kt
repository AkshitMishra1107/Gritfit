package `in`.gritfit.companion
import org.junit.Assert.*
import org.junit.Test
class SpokenValuesTest {
    @Test fun naturalMoneyAndTime(){
        assertEquals("five hundred",SpokenValues.number(500))
        assertEquals("one lakh twenty five thousand",SpokenValues.number(125000))
        assertEquals("five oh five in the evening",SpokenValues.time(17,5))
        assertEquals("midnight",SpokenValues.time(0,0))
        assertEquals("noon",SpokenValues.time(12,0))
        assertEquals("Pay five hundred rupees at seven thirty in the evening",SpokenValues.normalize("Pay â‚¹500 at 19:30"))
        assertEquals("five to six in the evening",SpokenValues.normalize("17:00–18:00"))
        assertEquals("one rupee",SpokenValues.normalize("INR 1"))
    }
}
