package `in`.gritfit.companion

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import androidx.work.*
import java.time.Instant

/** Alarm wakeups are checked against the current local schedule before display. */
object ScheduleAlarms {
    fun exactAllowed(context:Context):Boolean = Build.VERSION.SDK_INT<31 || context.getSystemService(AlarmManager::class.java).canScheduleExactAlarms()
    internal fun pending(context:Context,id:String,test:Boolean=false)=PendingIntent.getBroadcast(context,id.hashCode(),
        Intent(context,ScheduleAlarmReceiver::class.java).setData(Uri.parse("gritfit://alarm/${Uri.encode(id)}"))
            .putExtra("id",id).putExtra("test",test),PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
    @Synchronized fun clear(context:Context,includeTest:Boolean=true) {
        val prefs=context.getSharedPreferences("gritfit_alarms",Context.MODE_PRIVATE)
        val manager=context.getSystemService(AlarmManager::class.java)
        prefs.getStringSet("ids",emptySet()).orEmpty().forEach { manager.cancel(pending(context,it)) }
        if(includeTest) {
            manager.cancel(pending(context,"readiness-test",true))
            prefs.edit().clear().apply()
        } else prefs.edit().remove("ids").apply()
    }
    @Synchronized fun rebuild(context:Context) {
        clear(context,false)
        if(!WorkspaceMode.local(context) || !context.getSharedPreferences("gritfit_worker",Context.MODE_PRIVATE).getBoolean("reminders_enabled",false))return
        val records=runCatching { LocalWorkspace(context).device("/device/schedule").optJSONArray("reminders") }.getOrNull() ?: return
        val manager=context.getSystemService(AlarmManager::class.java)
        val ids=mutableSetOf<String>()
        for(i in 0 until minOf(records.length(),256)) {
            val item=records.getJSONObject(i)
            val id=item.optString("id")
            val at=runCatching{Instant.parse(item.optString("scheduled_at")).toEpochMilli()}.getOrNull() ?: continue
            if(!ReminderPolicy.shouldSchedule(id,at,System.currentTimeMillis()))continue
            val intent=pending(context,id)
            try {
                if(exactAllowed(context))manager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,at,intent)
                else manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,at,intent)
                ids.add(id)
            }catch(_:SecurityException){manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,at,intent);ids.add(id)}
        }
        context.getSharedPreferences("gritfit_alarms",Context.MODE_PRIVATE).edit().putStringSet("ids",ids).apply()
    }
    fun test(context:Context) {
        check(ReminderNotifications.allowed(context)){"Enable Gritfit notifications first."}
        val manager=context.getSystemService(AlarmManager::class.java)
        val pi=pending(context,"readiness-test",true)
        val at=System.currentTimeMillis()+10_000
        context.getSharedPreferences("gritfit_alarms",Context.MODE_PRIVATE).edit().putBoolean("test_pending",true).commit()
        try {
            if(exactAllowed(context))manager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,at,pi)
            else manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,at,pi)
        } catch(_:SecurityException) { manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,at,pi) }
    }
    fun enqueueRebuild(context:Context) {
        WorkManager.getInstance(context).enqueueUniqueWork("gritfit_schedule_rebuild",ExistingWorkPolicy.REPLACE,
            OneTimeWorkRequestBuilder<ScheduleRebuildWorker>().build())
    }
}

class ScheduleRebuildWorker(context:Context,p:WorkerParameters):CoroutineWorker(context,p) {
    override suspend fun doWork():Result { ScheduleAlarms.rebuild(applicationContext);return Result.success() }
}

class ScheduleAlarmReceiver:BroadcastReceiver() {
    override fun onReceive(context:Context,intent:Intent) {
        if(intent.getBooleanExtra("test",false)) {
            val prefs=context.getSharedPreferences("gritfit_alarms",Context.MODE_PRIVATE)
            if(!prefs.getBoolean("test_pending",false))return
            prefs.edit().remove("test_pending").apply()
            ReminderNotifications.show(context,"readiness-test","Gritfit test reminder","Your phone received this test reminder.","today")
        } else BackgroundWork.refreshReminders(context)
    }
}

class ScheduleRestoreReceiver:BroadcastReceiver() {
    override fun onReceive(context:Context,intent:Intent) {
        if(intent.action !in setOf(Intent.ACTION_BOOT_COMPLETED,Intent.ACTION_MY_PACKAGE_REPLACED,Intent.ACTION_TIMEZONE_CHANGED,Intent.ACTION_TIME_CHANGED,"android.app.action.SCHEDULE_EXACT_ALARM_PERMISSION_STATE_CHANGED"))return
        BackgroundWork.configure(context)
        ScheduleAlarms.enqueueRebuild(context)
    }
}
