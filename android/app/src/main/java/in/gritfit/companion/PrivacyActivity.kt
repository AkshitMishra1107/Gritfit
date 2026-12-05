package `in`.gritfit.companion

import android.app.Activity
import android.os.Bundle
import android.widget.TextView

class PrivacyActivity: Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(TextView(this).apply {
            textSize=17f;setPadding(32,48,32,32)
            text="Gritfit companion data\n\nYou choose the server and explicitly pair this device. A device token is encrypted with Android Keystore. Only that server receives your reports.\n\nUsage access: totals for a fixed list of social/video apps during your session windows. No screen content is read. Coverage is marked complete only when observation began before the window.\n\nHealth Connect: exercise start/end times and record IDs. Manually entered sessions are excluded. A paired-device report is not hardware-attested proof of exercise.\n\nYou can revoke permissions in Android Settings, cancel background sync here, revoke the device in Gritfit Connections, and export or delete all your records in Gritfit Settings. No data is sent to an analytics service."
        })
    }
}
