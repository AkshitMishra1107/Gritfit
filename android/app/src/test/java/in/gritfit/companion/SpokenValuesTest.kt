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
        assertEquals("Pay five hundred rupees at seven thirty in the evening",SpokenValues.normalize("Pay ₹500 at 19:30"))
        assertEquals("five to six in the evening",SpokenValues.normalize("17:00�18:00"))
        assertEquals("one rupee",SpokenValues.normalize("INR 1"))
    }
    @Test fun realDashVariantsAndAmPmNeverReadAsTwentyFourHourPrefixes(){
        listOf("–","—","−","-"," to ").forEach { separator ->
            assertEquals("five to six in the evening",SpokenValues.normalize("17:00${separator}18:00"))
        }
        assertEquals("five oh five in the evening.",SpokenValues.normalize("5:05 PM."))
        assertEquals("five thirty in the morning",SpokenValues.normalize("5:30 am"))
        assertEquals("noon, midnight",SpokenValues.normalize("12 pm, 12 am"))
        assertEquals("five to six in the evening",SpokenValues.normalize("5–6 pm"))
        assertEquals("eleven thirty in the morning to one in the afternoon",SpokenValues.normalize("11:30 am–1 pm"))
        assertEquals("eleven in the evening to one at night",SpokenValues.normalize("11 pm–1 am"))
    }
    @Test fun rupeesAndPaisePreserveActualAmountsAndSentencePunctuation(){
        assertEquals("Pay one lakh twenty five thousand rupees and fifty paise.",SpokenValues.normalize("Pay ₹1,25,000.50."))
        assertEquals("one rupee and five paise",SpokenValues.normalize("INR 1.05"))
        assertEquals("fifty paise",SpokenValues.normalize("₹0.50"))
        assertEquals("one paisa",SpokenValues.normalize("₹0.01"))
        assertEquals("minus five hundred rupees",SpokenValues.normalize("-₹500"))
        listOf("₹1.234","₹1,,000","₹1000000000").forEach { assertEquals(it,SpokenValues.normalize(it)) }
    }
    @Test fun localCalendarDatesUseRealWeekdayAndOrdinalWithLeapValidation(){
        assertEquals("Wednesday, the twelfth of May, two thousand twenty seven",SpokenValues.normalize("2027-05-12"))
        assertEquals("Tuesday, the twenty ninth of February, two thousand twenty eight",SpokenValues.normalize("2028-02-29"))
        assertEquals("2027-02-29",SpokenValues.normalize("2027-02-29"))
        assertEquals("thirty first",SpokenValues.ordinal(31))
        assertThrows(IllegalArgumentException::class.java){SpokenValues.ordinal(0)}
    }
    @Test fun timestampsKeepTheirExplicitOffsetWithoutInventingDeviceTimezone(){
        val day="Wednesday, the twelfth of May, two thousand twenty seven"
        assertEquals("$day at five oh five in the evening UTC",SpokenValues.normalize("2027-05-12T17:05:00Z"))
        assertEquals("$day at five oh five in the evening and seven seconds UTC plus five hours thirty minutes",SpokenValues.normalize("2027-05-12T17:05:07+05:30"))
        assertEquals("$day at five oh five in the evening",SpokenValues.normalize("2027-05-12T17:05"))
    }
    @Test fun countsOrdinalsAndPercentagesStayDistinctFromIdsAndInvalidValues(){
        assertEquals("Completed two of three sessions, with two days left.",SpokenValues.normalize("Completed 2 of 3 sessions, with 2 days left."))
        assertEquals("Your twenty first session took one point two five hours; seventy five percent.",SpokenValues.normalize("Your 21st session took 1.25 hours; 75%."))
        assertEquals("two thousand steps",SpokenValues.normalize("2,000 steps"))
        listOf("Ticket A17:05", "ID 1234567890", "25:30", "12:99", "2027-02-29", "Reference GFIT-1234").forEach { assertEquals(it,SpokenValues.normalize(it)) }
        assertThrows(IllegalArgumentException::class.java){SpokenValues.time(24,0)}
        assertThrows(IllegalArgumentException::class.java){SpokenValues.number(1000000000)}
    }
    @Test fun pronunciationChangesOnlyClearGreetingsAndNotMayDatesOrSimilarNames(){
        assertEquals("Hi, Ak shee. Your plan is ready.",SpokenValues.pronounceName("Hi, Akshi. Your plan is ready.","Akshi","Ak shee"))
        assertEquals("Hello Mae, the twelfth of May is ready.",SpokenValues.pronounceName("Hello May, the twelfth of May is ready.","May","Mae"))
        assertEquals("Hi Ravindra.",SpokenValues.pronounceName("Hi Ravindra.","Ravi","Ruh vee"))
        assertEquals("Hi Akshi.",SpokenValues.pronounceName("Hi Akshi.","Akshi","<speak>name</speak>"))
        assertTrue(SpokenValues.validPronunciation("Ruh vee"))
        assertFalse(SpokenValues.validPronunciation("line\nbreak"))
    }
}
