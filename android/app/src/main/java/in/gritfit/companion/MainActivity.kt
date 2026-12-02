package `in`.gritfit.companion

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.provider.Settings
import android.text.InputType
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.lifecycle.lifecycleScope
import androidx.work.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.util.concurrent.TimeUnit

class MainActivity: ComponentActivity() {
    private lateinit var status: TextView
    private lateinit var secrets: DeviceSecrets
    private val requestHealth = registerForActivityResult(PermissionController.createRequestPermissionResultContract()) { granted ->
        status.text = if (HealthPermission.getReadPermission(ExerciseSessionRecord::class) in granted) "Exercise access granted. Use Sync to send eligible sessions." else "Exercise access not granted. Usage sync remains optional."
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        secrets = DeviceSecrets(this)
        val density = resources.displayMetrics.density
        fun px(n: Int) = (n * density).toInt()
        val layout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(px(24),px(32),px(24),px(24)) }
        fun text(value: String, size: Float = 16f) = TextView(this).apply { text = value; textSize = size; setTextColor(Color.rgb(32,42,54)); setPadding(0,px(12),0,px(12)); layout.addView(this) }
        fun button(value: String, action: () -> Unit) { layout.addView(Button(this).apply { text=value; setOnClickListener { action() } }) }
        text("gritfit.", 36f)
        text("Connect your own movement.", 23f)
        text("Pair with a personal account. Gritfit reads only exercise sessions and total distraction-app minutes for your scheduled windows. No screen content, location, call logs or contacts are read.")
        text("Server URL")
        val base = EditText(this).apply { inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI; setText(secrets.baseUrl().ifEmpty { "http://10.0.2.2:8000" }); hint="https://your-server" }
        layout.addView(base)
        text("Device token from Connections")
        val token = EditText(this).apply { inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD; hint=if(secrets.token().isEmpty()) "Paste the one-time pairing token" else "Token is already securely stored" }
        layout.addView(token)
        status = text("Not synced yet.")
        button("Save pairing") {
            if (base.text.isBlank() || (token.text.isBlank() && secrets.token().isEmpty())) { status.text="Enter a server URL and pairing token." }
            else { secrets.save(base.text.toString().trim(),token.text.toString().trim().ifEmpty { secrets.token() }); token.text.clear(); status.text="Pairing saved in Android Keystore. Test it with Sync." }
        }
        button("Allow Android usage access") { startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS)) }
        button("Allow Health Connect exercise access") {
            if (HealthConnectClient.getSdkStatus(this) == HealthConnectClient.SDK_AVAILABLE) requestHealth.launch(setOf(HealthPermission.getReadPermission(ExerciseSessionRecord::class)))
            else status.text="Install or update Health Connect first. On Android 14+, find it in Settings."
        }
        button("Sync usage & exercise now") {
            status.text="Syncing only your scheduled windows…"
            lifecycleScope.launch {
                status.text=try { withContext(Dispatchers.IO) { CompanionSync(this@MainActivity).run(true) } } catch(cancelled: CancellationException) { throw cancelled } catch(e: Exception) { e.message ?: "Sync failed. Check pairing and server access." }
            }
        }
        layout.addView(Switch(this).apply {
            text="Sync app usage in the background"; isChecked=getSharedPreferences("gritfit_worker",MODE_PRIVATE).getBoolean("enabled",false)
            setOnCheckedChangeListener { _, enabled ->
                getSharedPreferences("gritfit_worker",MODE_PRIVATE).edit().putBoolean("enabled",enabled).apply()
                val manager=WorkManager.getInstance(this@MainActivity)
                if(enabled) manager.enqueueUniquePeriodicWork("gritfit_usage",ExistingPeriodicWorkPolicy.KEEP,
                    PeriodicWorkRequestBuilder<UsageSyncWorker>(15,TimeUnit.MINUTES).setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build())
                else manager.cancelUniqueWork("gritfit_usage")
            }
        })
        text("Background sync sends usage totals only. Health Connect exercise data is read when you press Sync. App totals cannot distinguish Reels from other Instagram usage, or Shorts from other YouTube usage.", 14f)
        button("Forget this device locally") { secrets.clear(); getSharedPreferences("gritfit_worker",MODE_PRIVATE).edit().putBoolean("enabled",false).apply(); WorkManager.getInstance(this).cancelUniqueWork("gritfit_usage"); status.text="Local token deleted. Also revoke this device in the web app." }
        button("Read data & permission details") { startActivity(Intent(this,PrivacyActivity::class.java)) }
        setContentView(ScrollView(this).apply { addView(layout) })
    }
    override fun onResume() {
        super.onResume()
        if(::secrets.isInitialized) { if(UsageCollector.hasPermission(this)) secrets.startObserving() else secrets.stopObserving() }
    }
}
