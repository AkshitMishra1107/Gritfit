package `in`.gritfit.companion

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class DeviceSettingsActivity : ComponentActivity() {
    private lateinit var status: TextView
    private lateinit var secrets: DeviceSecrets
    private val requestHealth = registerForActivityResult(PermissionController.createRequestPermissionResultContract()) { granted ->
        status.text = if (HealthPermission.getReadPermission(ExerciseSessionRecord::class) in granted)
            "Exercise access granted. Press Sync to send eligible exercise sessions." else "Exercise access not granted."
    }
    private val requestNotifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        getSharedPreferences("gritfit_worker", MODE_PRIVATE).edit().putBoolean("reminders_enabled", granted).apply()
        BackgroundWork.configure(this)
        status.text = if (granted) "Phone reminders enabled. Android power settings can affect delivery." else "Phone reminders are off. You can enable them in Android Settings."
        render()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        secrets = DeviceSecrets(this)
        render()
    }

    private fun render() {
        val preferences = getSharedPreferences("gritfit_worker", MODE_PRIVATE)
        val density = resources.displayMetrics.density
        fun px(n: Int) = (n * density).toInt()
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(px(24), px(24), px(24), px(32))
            setBackgroundColor(Color.rgb(246, 247, 249))
        }
        fun text(value: String, size: Float = 16f) = TextView(this).apply {
            text = value; textSize = size; setTextColor(Color.rgb(32, 42, 54))
            setPadding(0, px(10), 0, px(10)); layout.addView(this)
        }
        fun button(value: String, action: () -> Unit) {
            layout.addView(Button(this).apply { text = value; setOnClickListener { action() } })
        }
        fun toggle(value: String, key: String, changed: ((Boolean) -> Unit)? = null) {
            layout.addView(Switch(this).apply {
                text = value; minHeight = px(52); isChecked = preferences.getBoolean(key, false)
                setOnCheckedChangeListener { _, enabled ->
                    if (changed != null) changed(enabled) else {
                        preferences.edit().putBoolean(key, enabled).apply(); BackgroundWork.configure(this@DeviceSettingsActivity)
                    }
                }
            })
        }
        text("Your phone, your choice.", 27f)
        val local = WorkspaceMode.local(this)
        text(if (local) "Your plan lives privately on this phone. No server address or pairing token is needed."
            else if (secrets.token().isEmpty()) "Not connected. Open Phone & apps in Gritfit and choose Connect this phone."
            else "Connected to ${secrets.baseUrl()}. Revoke the device in Phone & apps to stop server access.")
        status = text("No data sync has been requested on this screen.")
        button("Allow app usage access") { startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS)) }
        if(!local)button("Allow Health Connect exercise access") {
            if (HealthConnectClient.getSdkStatus(this) == HealthConnectClient.SDK_AVAILABLE) {
                requestHealth.launch(setOf(HealthPermission.getReadPermission(ExerciseSessionRecord::class)))
            } else status.text = "Install or update Health Connect first. On Android 14+, find it in Settings."
        }
        button(if(local)"Sync permitted app-usage totals" else "Sync usage & exercise now") {
            status.text = "Syncing only scheduled windows…"
            lifecycleScope.launch {
                status.text = try { withContext(Dispatchers.IO) { CompanionSync(this@DeviceSettingsActivity).run(true) } }
                catch (cancelled: CancellationException) { throw cancelled }
                catch (e: Exception) { e.message ?: "Sync failed. Check connection and permissions." }
            }
        }
        toggle("Sync app usage in the background", "enabled")
        text("Background usage sync runs about every 15 minutes when Android permits it. It reads totals for selected apps, not screen content or Reels/Shorts separately. Exercise data is read only when you press Sync; background Health Connect access is not requested.", 14f)
        toggle("Show Gritfit reminders on this phone", "reminders_enabled") { enabled ->
            if (enabled && Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                requestNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else {
                preferences.edit().putBoolean("reminders_enabled", enabled).apply()
                BackgroundWork.configure(this)
                if (enabled) BackgroundWork.refreshReminders(this)
            }
        }
        toggle("Read reminders aloud with the phone's voice", "voice_reminders")
        text("Spoken reminders use an installed offline Android voice. They may be heard by people nearby. They respect silent mode and 9 PM–8 AM quiet hours. Android can delay background work. Phone reminders work without internet; optional server mode needs its host to be reachable.", 14f)
        text(if(ScheduleAlarms.exactAllowed(this)) "Precise alarm access is available. Device power settings can still affect reminders." else "Precise alarms are unavailable. Android may delay reminders.",14f)
        button("Send a test reminder in ten seconds") {
            status.text=try { ScheduleAlarms.test(this);"Test scheduled. Lock your phone to check the private preview." } catch(e:Exception) { e.message ?: "Enable notifications first." }
        }
        if(Build.VERSION.SDK_INT>=31)button("Alarms and reminders access") { startActivity(Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM).setData(android.net.Uri.parse("package:"+packageName))) }
        button("Phone battery settings") { startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)) }
        text("If your phone has a separate autostart setting, review Gritfit there if reminders fail. Test reminders before relying on them.",14f)
        button("Android notification settings") {
            startActivity(Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, packageName))
        }
        button(if (local) "Turn off phone sync & reminders" else "Forget connection on this phone") {
            BackgroundWork.forget(this); status.text = if (local) "Phone sync and reminders are off. Your saved plan is still on this phone." else "Connection removed. Also revoke this device in Gritfit Phone & apps."
        }
        button("Read data & permission details") { startActivity(Intent(this, PrivacyActivity::class.java)) }
        button("Return to Gritfit") { finish() }
        setContentView(ScrollView(this).apply { addView(layout) })
    }

    override fun onResume() {
        super.onResume()
        if (::secrets.isInitialized) {
            if (UsageCollector.hasPermission(this)) secrets.startObserving() else secrets.stopObserving()
            ScheduleAlarms.enqueueRebuild(this)
        }
    }
}
