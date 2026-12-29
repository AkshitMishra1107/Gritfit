package `in`.gritfit.companion

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat

object ReminderNotifications {
    private const val CHANNEL = "gritfit_reminders"

    fun allowed(context: Context): Boolean {
        if (Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return false
        val manager = context.getSystemService(NotificationManager::class.java)
        return NotificationManagerCompat.from(context).areNotificationsEnabled() &&
            manager.getNotificationChannel(CHANNEL)?.importance != NotificationManager.IMPORTANCE_NONE
    }

    fun show(context: Context, id: String, title: String, body: String, route: String, windowId:String = ""): Boolean {
        if (!allowed(context)) return false
        val manager = context.getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel(CHANNEL,"Gritfit session reminders",NotificationManager.IMPORTANCE_DEFAULT).apply {
            description = "Your own sessions and recovery reminders. No paid messaging service."
            lockscreenVisibility = android.app.Notification.VISIBILITY_PRIVATE
        })
        val open = Intent(context,FullAppActivity::class.java).setAction("in.gritfit.OPEN_REMINDER")
            .setData(Uri.parse("gritfit://reminder/${Uri.encode(id)}"))
            .putExtra("route",ReminderPolicy.route(route)).putExtra("session_id",windowId)
            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        val pending = PendingIntent.getActivity(context,id.hashCode(),open,PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val public = NotificationCompat.Builder(context,CHANNEL).setSmallIcon(R.drawable.ic_notification)
            .setContentTitle("Gritfit reminder").setContentText("Open Gritfit to see your next step.").build()
        val notification = NotificationCompat.Builder(context,CHANNEL).setSmallIcon(R.drawable.ic_notification)
            .setContentTitle("Gritfit").setContentText("Open your planned session to choose the next step.")
            .setStyle(NotificationCompat.BigTextStyle().bigText("Your Gritfit plan is ready. Open the app to review your session."))
            .setContentIntent(pending).setAutoCancel(true).setOnlyAlertOnce(true)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE).setPublicVersion(public).apply {
                if(windowId.matches(Regex("[A-Za-z0-9_-]{1,160}"))) {
                    for((action,label) in listOf("start" to "Start","move" to "Move","unwell" to "Unwell")) {
                        val actionIntent=Intent(context,FullAppActivity::class.java).setAction("in.gritfit.REMINDER_ACTION")
                            .setData(Uri.parse("gritfit://reminder/" + Uri.encode(id) + "/" + action))
                            .putExtra("route","today").putExtra("session_id",windowId).putExtra("session_action",action)
                            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                        val actionPending=PendingIntent.getActivity(context,(id+action).hashCode(),actionIntent,PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
                        addAction(0,label,actionPending)
                    }
                }
            }.build()
        return try { manager.notify(id,id.hashCode(),notification); true } catch (_: SecurityException) { false }
    }

    fun seen(context: Context, id: String) = id in context.getSharedPreferences("gritfit_reminders",Context.MODE_PRIVATE)
        .getStringSet("seen",emptySet()).orEmpty()
    fun remember(context: Context, id: String) {
        val preferences = context.getSharedPreferences("gritfit_reminders",Context.MODE_PRIVATE)
        val ids = preferences.getStringSet("seen",emptySet()).orEmpty().toMutableSet()
        ids.add(id); preferences.edit().putStringSet("seen",ids.toList().takeLast(200).toSet()).apply()
    }
    fun clear(context: Context) {
        context.getSystemService(NotificationManager::class.java).cancelAll()
        context.getSharedPreferences("gritfit_reminders",Context.MODE_PRIVATE).edit().clear().apply()
    }
}
