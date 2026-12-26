package `in`.gritfit.companion

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.time.LocalTime

class ReminderWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context,params) {
    companion object { private val lock = Mutex() }
    override suspend fun doWork(): Result = lock.withLock {
        val context = applicationContext
        val preferences = context.getSharedPreferences("gritfit_worker",Context.MODE_PRIVATE)
        val secrets = DeviceSecrets(context)
        val token = secrets.token(); val server = secrets.baseUrl()
        val local = WorkspaceMode.local(context)
        fun sameWorkspace() = WorkspaceMode.local(context) == local && secrets.token() == token && secrets.baseUrl() == server
        if ((!local && token.isEmpty()) || !preferences.getBoolean("reminders_enabled",false) ||
            !ReminderNotifications.allowed(context) || (!local && !ReminderPolicy.allowedHour(LocalTime.now().hour))) return@withLock Result.success()
        try {
            val api = GritfitApi(secrets,context)
            val reminders = withContext(Dispatchers.IO) { api.request("/api/device/reminders").getJSONArray("reminders") }
            for (index in 0 until minOf(reminders.length(),20)) {
                if (!sameWorkspace() || !preferences.getBoolean("reminders_enabled",false)) break
                val reminder = reminders.getJSONObject(index); val id = reminder.optString("id")
                if (!ReminderPolicy.validId(id)) continue
                val seen = ReminderNotifications.seen(context,id)
                if (!seen) {
                    if (!ReminderNotifications.show(context,id,reminder.optString("title","Gritfit reminder"),
                        reminder.optString("body","Open your session to choose the next step."),reminder.optString("route","coach"),reminder.optString("window_id"))) break
                    ReminderNotifications.remember(context,id)
                }
                withContext(Dispatchers.IO) { api.request("/api/device/reminders/ack",JSONObject().put("id",id)) }
                if (!seen && preferences.getBoolean("voice_reminders",false) && preferences.getBoolean("reminders_enabled",false) &&
                    sameWorkspace() && (local || ReminderPolicy.allowedHour(LocalTime.now().hour))) {
                    if(!context.getSystemService(android.app.KeyguardManager::class.java).isKeyguardLocked)
                        OfflineReminderVoice.speak(context,"Your Gritfit session is ready. Open the app when you are ready.")
                }
            }
            ScheduleAlarms.rebuild(context)
            Result.success()
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { if (runAttemptCount < 3) Result.retry() else Result.failure() }
    }
}
