package `in`.gritfit.companion

import android.app.Activity
import android.os.Bundle
import android.widget.TextView
import android.widget.ScrollView

class PrivacyActivity: Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(ScrollView(this).apply { addView(TextView(this@PrivacyActivity).apply {
            textSize=17f;setPadding(32,48,32,32)
            text="Gritfit phone data\n\nYou choose your Gritfit server. Your account, sessions and saved recording are stored there. The app needs that server to remain reachable. No paid service is needed for the local app.\n\nPhone connection is separate and optional. A device token is encrypted with Android Keystore. Only the explicitly paired server receives device reports.\n\nUsage access: totals for a fixed list of social/video apps during session windows. No screen content is read; Reels/Shorts are not identified separately. Coverage is complete only when observation began before the window and Android supplies sufficient history.\n\nHealth Connect: exercise start/end times and record IDs, only when you press Sync. Manually entered sessions are excluded. Device reports are not hardware-attested proof of exercise.\n\nMicrophone: requested only when you record your own reason in Gritfit. The app asks before granting microphone access to your chosen server; other websites cannot use the native phone connection.\n\nNotifications: optional server reminders, fetched in the background about every 15 minutes when Android permits. Delivery is best effort. Optional spoken reminders use an installed offline phone voice, not a clone, and can be heard nearby. They respect silent mode and 9 PM–8 AM quiet hours.\n\nRevoke permissions in Android Settings, turn off background work in Phone settings, revoke the device in Connections, or export/delete your account in Gritfit Settings. No analytics SDK is included."
        }) })
    }
}
