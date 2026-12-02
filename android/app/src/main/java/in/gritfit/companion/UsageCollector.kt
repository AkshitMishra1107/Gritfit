package `in`.gritfit.companion

import android.app.AppOpsManager
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.os.Process
import java.time.Instant

object UsageCollector {
    private val distractionPackages = setOf("com.instagram.android", "com.google.android.youtube", "com.facebook.katana", "com.snapchat.android", "com.zhiliaoapp.musically")
    fun hasPermission(context: Context): Boolean {
        val ops = context.getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
        return ops.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), context.packageName) == AppOpsManager.MODE_ALLOWED
    }
    fun minutes(context: Context, start: Instant, end: Instant): Double {
        require(hasPermission(context)) { "Grant Android usage access first." }
        val manager = context.getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
        val from = start.toEpochMilli(); val until = end.toEpochMilli()
        val events = manager.queryEvents(from - 86400000, until)
        val item = UsageEvents.Event()
        var current: String? = null; var changedAt = from; var total = 0L
        fun close(at: Long) {
            if (current in distractionPackages) total += (at.coerceIn(from, until) - changedAt.coerceIn(from, until)).coerceAtLeast(0)
            changedAt = at
        }
        while (events.hasNextEvent()) {
            events.getNextEvent(item)
            when (item.eventType) {
                UsageEvents.Event.ACTIVITY_RESUMED -> { close(item.timeStamp); current = item.packageName }
                UsageEvents.Event.ACTIVITY_PAUSED -> if (current == item.packageName) { close(item.timeStamp); current = null }
                UsageEvents.Event.SCREEN_NON_INTERACTIVE -> { close(item.timeStamp); current = null }
            }
        }
        close(until)
        return total.coerceIn(0, until - from) / 60000.0
    }
}
