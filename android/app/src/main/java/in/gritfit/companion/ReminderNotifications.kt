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

    fun show(context: Context, id: String, title: String, body: String, route: String): Boolean {
        if (!allowed(context)) return false
        val manager = context.getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel(CHANNEL,"Gritfit session reminders",NotificationManager.IMPORTANCE_DEFAULT).apply {
            description = "Your own sessions and recovery reminders. No paid messaging service."
            lockscreenVisibility = android.app.Notification.VISIBILITY_PRIVATE
        })
        val open = Intent(context,FullAppActivity::class.java).setAction("in.gritfit.OPEN_REMINDER")
            .setData(Uri.parse("gritfit://reminder/${Uri.encode(id)}"))
            .putExtra("route",ReminderPolicy.route(route))
            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        val pending = PendingIntent.getActivity(context,id.hashCode(),open,PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val public = NotificationCompat.Builder(context,CHANNEL).setSmallIcon(R.drawable.ic_notification)
            .setContentTitle("Gritfit reminder").setContentText("Open Gritfit to see your next step.").build()
        val notification = NotificationCompat.Builder(context,CHANNEL).setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(title.take(100)).setContentText(body.take(600))
            .setStyle(NotificationCompat.BigTextStyle().bigText(body.take(600)))
            .setContentIntent(pending).setAutoCancel(true).setOnlyAlertOnce(true)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE).setPublicVersion(public).build()
        return try { manager.notify(id.hashCode(),notification); true } catch (_: SecurityException) { false }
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
