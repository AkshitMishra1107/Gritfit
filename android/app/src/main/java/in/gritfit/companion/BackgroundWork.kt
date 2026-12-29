package `in`.gritfit.companion

import android.content.Context
import androidx.work.*
import java.util.concurrent.TimeUnit

object BackgroundWork {
    private fun constraints(context: Context): Constraints = Constraints.Builder().apply {
        if (!WorkspaceMode.local(context)) setRequiredNetworkType(NetworkType.CONNECTED)
    }.build()
    fun configure(context: Context) {
        val preferences = context.getSharedPreferences("gritfit_worker", Context.MODE_PRIVATE)
        val manager = WorkManager.getInstance(context)
        val online = constraints(context)
        if (preferences.getBoolean("enabled", false)) {
            manager.enqueueUniquePeriodicWork("gritfit_usage", ExistingPeriodicWorkPolicy.UPDATE,
                PeriodicWorkRequestBuilder<UsageSyncWorker>(15, TimeUnit.MINUTES).setConstraints(online).build())
        } else manager.cancelUniqueWork("gritfit_usage")
        if (preferences.getBoolean("reminders_enabled", false)) {
            manager.enqueueUniquePeriodicWork("gritfit_reminders", ExistingPeriodicWorkPolicy.UPDATE,
                PeriodicWorkRequestBuilder<ReminderWorker>(15, TimeUnit.MINUTES).setConstraints(online).build())
        } else {
            manager.cancelUniqueWork("gritfit_reminders")
            manager.cancelUniqueWork("gritfit_reminders_now")
        }
        if (WorkspaceMode.local(context) && preferences.getBoolean("reminders_enabled",false)) ScheduleAlarms.enqueueRebuild(context)
        else ScheduleAlarms.clear(context)
        if(WorkspaceMode.local(context) && context.getSharedPreferences("gritfit_sms",Context.MODE_PRIVATE).getBoolean("enabled",false)) {
            manager.enqueueUniquePeriodicWork("gritfit_sms",ExistingPeriodicWorkPolicy.UPDATE,
                PeriodicWorkRequestBuilder<AccountabilitySmsWorker>(15,TimeUnit.MINUTES).build())
        } else { manager.cancelUniqueWork("gritfit_sms");manager.cancelUniqueWork("gritfit_sms_now") }
    }

    fun refreshReminders(context: Context) {
        refreshSms(context)
        if (context.getSharedPreferences("gritfit_worker", Context.MODE_PRIVATE).getBoolean("reminders_enabled", false) &&
            (WorkspaceMode.local(context) || DeviceSecrets(context).token().isNotEmpty())) {
            WorkManager.getInstance(context).enqueueUniqueWork("gritfit_reminders_now", ExistingWorkPolicy.KEEP,
                OneTimeWorkRequestBuilder<ReminderWorker>().setConstraints(constraints(context)).build())
        }
    }

    fun scheduleSms(context:Context,at:String) {
        val instant=runCatching { java.time.Instant.parse(at) }.getOrNull() ?: return
        val delay=maxOf(1000L,instant.toEpochMilli()-System.currentTimeMillis())
        WorkManager.getInstance(context).enqueueUniqueWork("gritfit_sms_due",ExistingWorkPolicy.REPLACE,
            OneTimeWorkRequestBuilder<AccountabilitySmsWorker>().setInitialDelay(delay,TimeUnit.MILLISECONDS).build())
    }

    fun refreshSms(context:Context) {
        if(WorkspaceMode.local(context) && context.getSharedPreferences("gritfit_sms",Context.MODE_PRIVATE).getBoolean("enabled",false))
            WorkManager.getInstance(context).enqueueUniqueWork("gritfit_sms_now",ExistingWorkPolicy.KEEP,OneTimeWorkRequestBuilder<AccountabilitySmsWorker>().build())
    }

    fun forget(context: Context) {
        DeviceSecrets(context).clear()
        context.getSharedPreferences("gritfit_worker", Context.MODE_PRIVATE).edit().clear().apply()
        context.getSharedPreferences("gritfit_sms",Context.MODE_PRIVATE).edit().clear().apply()
        val manager = WorkManager.getInstance(context)
        manager.cancelUniqueWork("gritfit_usage")
        manager.cancelUniqueWork("gritfit_reminders")
        manager.cancelUniqueWork("gritfit_reminders_now")
        manager.cancelUniqueWork("gritfit_sms")
        manager.cancelUniqueWork("gritfit_sms_now")
        ScheduleAlarms.clear(context)
        manager.cancelUniqueWork("gritfit_sms_due")
        manager.cancelUniqueWork("gritfit_schedule_rebuild")
        ReminderNotifications.clear(context)
    }
}
