package `in`.gritfit.companion

enum class UsageKind { RESUMED, PAUSED, SCREEN_OFF, RESTART }
data class UsageSample(val at: Long, val kind: UsageKind, val app: String = "", val activity: String = "")
data class UsageReport(val minutes: Double, val coverageComplete: Boolean)

/** Union of resumed selected-app activities; never sums overlapping app intervals twice. */
object UsageTimeline {
    fun summarize(events: Sequence<UsageSample>, from: Long, until: Long, selected: Set<String>): UsageReport {
        require(until > from)
        val active = mutableSetOf<Pair<String, String>>()
        var knownBoundary = false
        var boundaryChecked = false
        var complete = true
        var changedAt = from
        var previous = Long.MIN_VALUE
        var total = 0L
        fun close(at: Long) {
            if (at >= from && !boundaryChecked) {
                complete = complete && knownBoundary
                boundaryChecked = true
            }
            if (active.any { it.first in selected }) {
                total += (at.coerceIn(from, until) - changedAt.coerceIn(from, until)).coerceAtLeast(0)
            }
            changedAt = at
        }
        for (item in events) {
            if (item.at < previous) return UsageReport(0.0, false)
            previous = item.at
            if (item.at >= until) break
            close(item.at)
            when (item.kind) {
                UsageKind.RESUMED -> active.add(item.app to item.activity)
                UsageKind.PAUSED -> active.remove(item.app to item.activity)
                UsageKind.SCREEN_OFF, UsageKind.RESTART -> {
                    active.clear()
                    // A retained screen-off or boot event establishes an empty initial state.
                    knownBoundary = true
                    if (item.kind == UsageKind.RESTART && item.at >= from) complete = false
                }
            }
        }
        close(until)
        return UsageReport(total.coerceIn(0, until - from) / 60_000.0, complete)
    }
}
