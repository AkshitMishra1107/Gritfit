package `in`.gritfit.companion

import android.app.AppOpsManager
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.os.Process
import android.os.UserManager
import java.time.Instant

object UsageCollector {
    private val distractionPackages = setOf("com.instagram.android", "com.google.android.youtube", "com.facebook.katana", "com.snapchat.android", "com.zhiliaoapp.musically")
    fun hasPermission(context: Context): Boolean {
        val ops = context.getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
        return ops.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), context.packageName) == AppOpsManager.MODE_ALLOWED
    }
    fun report(context: Context, start: Instant, end: Instant): UsageReport {
        require(hasPermission(context)) { "Grant Android usage access first." }
        check((context.getSystemService(Context.USER_SERVICE) as UserManager).isUserUnlocked) { "Unlock this device before syncing app usage." }
        val manager = context.getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
        val from = start.toEpochMilli(); val until = end.toEpochMilli()
        val events = checkNotNull(manager.queryEvents(from - 86_400_000, until)) { "Android usage history is unavailable. No complete report was sent." }
        val samples = sequence {
            val item = UsageEvents.Event()
            while (events.hasNextEvent()) {
                events.getNextEvent(item)
                @Suppress("DEPRECATION")
                val kind = when (item.eventType) {
                    UsageEvents.Event.MOVE_TO_FOREGROUND -> UsageKind.RESUMED
                    UsageEvents.Event.MOVE_TO_BACKGROUND -> UsageKind.PAUSED
                    UsageEvents.Event.SCREEN_NON_INTERACTIVE, UsageEvents.Event.KEYGUARD_SHOWN -> UsageKind.SCREEN_OFF
                    UsageEvents.Event.DEVICE_SHUTDOWN, UsageEvents.Event.DEVICE_STARTUP -> UsageKind.RESTART
                    else -> null
                }
                if (kind != null) yield(UsageSample(item.timeStamp, kind, item.packageName ?: "", item.className ?: ""))
            }
        }
        val result = UsageTimeline.summarize(samples, from, until, distractionPackages)
        check(hasPermission(context)) { "Usage access changed during sync. No complete report was sent." }
        return result
    }
}
