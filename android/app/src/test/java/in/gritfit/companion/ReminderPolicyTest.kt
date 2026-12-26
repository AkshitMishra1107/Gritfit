package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class ReminderPolicyTest {
    @Test fun quietHoursCoverBothSidesOfMidnight() {
        listOf(0,3,7,21,23).forEach { assertFalse(ReminderPolicy.allowedHour(it)) }
        listOf(8,12,20).forEach { assertTrue(ReminderPolicy.allowedHour(it)) }
    }
    @Test fun notificationCannotNavigateToArbitraryUrlOrRoute() {
        assertEquals("schedule",ReminderPolicy.route("schedule"))
        listOf("https://attacker.example","javascript:alert(1)","admin","../../settings").forEach {
            assertEquals("coach",ReminderPolicy.route(it))
        }
    }
    @Test fun malformedReminderIdsAreNotPostedOrAcknowledged() {
        assertTrue(ReminderPolicy.validId("window-123:recovery"))
        assertFalse(ReminderPolicy.validId(""))
        assertFalse(ReminderPolicy.validId("line\nbreak"))
        assertFalse(ReminderPolicy.validId("x".repeat(161)))
    }
    @Test fun pastAndBoundaryAlarmsAreExcludedAfterReschedule() {
        assertFalse(ReminderPolicy.shouldSchedule("session:open",999,1000))
        assertFalse(ReminderPolicy.shouldSchedule("session:open",1000,1000))
        assertTrue(ReminderPolicy.shouldSchedule("session:open",1001,1000))
        assertFalse(ReminderPolicy.shouldSchedule("",1001,1000))
    }
}
