package `in`.gritfit.companion

import android.content.Context
import androidx.work.*
import java.util.concurrent.TimeUnit

object BackgroundWork {
    fun configure(context: Context) {
        val preferences = context.getSharedPreferences("gritfit_worker", Context.MODE_PRIVATE)
        val manager = WorkManager.getInstance(context)
        val online = Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()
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
    }

    fun refreshReminders(context: Context) {
        if (context.getSharedPreferences("gritfit_worker", Context.MODE_PRIVATE).getBoolean("reminders_enabled", false) &&
            DeviceSecrets(context).token().isNotEmpty()) {
            WorkManager.getInstance(context).enqueueUniqueWork("gritfit_reminders_now", ExistingWorkPolicy.KEEP,
                OneTimeWorkRequestBuilder<ReminderWorker>().setConstraints(Constraints.Builder()
                    .setRequiredNetworkType(NetworkType.CONNECTED).build()).build())
        }
    }

    fun forget(context: Context) {
        DeviceSecrets(context).clear()
        context.getSharedPreferences("gritfit_worker", Context.MODE_PRIVATE).edit().clear().apply()
        val manager = WorkManager.getInstance(context)
        manager.cancelUniqueWork("gritfit_usage")
        manager.cancelUniqueWork("gritfit_reminders")
        manager.cancelUniqueWork("gritfit_reminders_now")
        ReminderNotifications.clear(context)
    }
}
