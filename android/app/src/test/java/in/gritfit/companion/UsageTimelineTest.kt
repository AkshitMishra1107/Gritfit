package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class UsageTimelineTest {
    private val selected = setOf("social")
    private fun event(minute: Long, kind: UsageKind, app: String = "", activity: String = "") =
        UsageSample(minute * 60_000, kind, app, activity)
    private fun report(vararg events: UsageSample) = UsageTimeline.summarize(events.asSequence(), 0, 20 * 60_000, selected)

    @Test fun clipsAnActivityAlreadyOpenAtWindowStart() {
        val result = report(event(-10, UsageKind.SCREEN_OFF), event(-5, UsageKind.RESUMED, "social", "one"), event(5, UsageKind.PAUSED, "social", "one"))
        assertEquals(5.0, result.minutes, 0.001)
        assertTrue(result.coverageComplete)
    }

    @Test fun aSecondResumedActivityDoesNotEraseTheFirst() {
        val result = report(event(-10, UsageKind.SCREEN_OFF), event(0, UsageKind.RESUMED, "social", "one"),
            event(5, UsageKind.RESUMED, "other", "two"), event(10, UsageKind.PAUSED, "other", "two"),
            event(15, UsageKind.PAUSED, "social", "one"))
        assertEquals(15.0, result.minutes, 0.001)
    }

    @Test fun pausingOneActivityDoesNotCloseAnotherFromTheSameApp() {
        val result = report(event(-10, UsageKind.SCREEN_OFF), event(0, UsageKind.RESUMED, "social", "one"),
            event(5, UsageKind.RESUMED, "social", "two"), event(6, UsageKind.PAUSED, "social", "one"),
            event(15, UsageKind.PAUSED, "social", "two"))
        assertEquals(15.0, result.minutes, 0.001)
    }

    @Test fun emptyHistoryCannotClaimCompleteCoverage() { assertFalse(report().coverageComplete) }

    @Test fun missingWindowBoundaryCannotClaimCompleteCoverage() {
        assertFalse(report(event(5, UsageKind.RESUMED, "social", "one")).coverageComplete)
    }

    @Test fun aRestartWithinTheWindowMakesCoveragePartial() {
        val result = report(event(-10, UsageKind.SCREEN_OFF), event(0, UsageKind.RESUMED, "social", "one"), event(10, UsageKind.RESTART))
        assertEquals(10.0, result.minutes, 0.001)
        assertFalse(result.coverageComplete)
    }

    @Test fun screenOffClosesAllActivities() {
        val result = report(event(-10, UsageKind.SCREEN_OFF), event(0, UsageKind.RESUMED, "social", "one"), event(10, UsageKind.SCREEN_OFF))
        assertEquals(10.0, result.minutes, 0.001)
        assertTrue(result.coverageComplete)
    }

    @Test fun outOfOrderEventsCannotClaimCompleteCoverage() {
        val result = report(event(-10, UsageKind.SCREEN_OFF), event(10, UsageKind.RESUMED, "social", "one"), event(5, UsageKind.PAUSED, "social", "one"))
        assertFalse(result.coverageComplete)
    }
}
