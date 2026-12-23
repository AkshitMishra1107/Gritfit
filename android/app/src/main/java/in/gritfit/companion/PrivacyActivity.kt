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
            text="Gritfit phone data\n\nThe default workspace, commitment rules and interface run on this phone. The saved workspace is encrypted using Android Keystore. A separate server is optional.\n\nCamera: app-only captures are assessed in memory with bundled local models. No gallery upload, saved photo history, photo export or cloud image processing. Captures are discarded after assessment/cancellation. Model results describe activity context, not proof of effort or honesty.\n\nMicrophone: tap to talk uses your installed Android recognition service. Offline recognition depends on that service and installed language data; it may use the network. Text remains available. Spoken replies use an installed offline English phone voice. Voice preference cannot guarantee that every device has separate male/female voices.\n\nUsage access: aggregate social/video app totals during chosen windows. No screen content, private messages or browsing history. Reels/Shorts cannot be isolated from entire app usage. Incomplete coverage stays unknown.\n\nHealth Connect: optional exercise times and record IDs, only with OS permission; manually entered records are excluded. Device reports are not hardware-attested workout proof.\n\nFriend SMS: separate opt-in SEND_SMS and RECEIVE_SMS permissions and an included-SIM-allowance acknowledgement. Carrier fees are possible. Only prepared agreed recipients/messages send. New incoming messages are immediately discarded unless they are the chosen friend's exact GFIT JOIN/CLOSE acknowledgement. No SMS history or unrelated messages are saved or logged.\n\nNotifications and background work are optional and best effort. Android may delay them. Rest exemptions remain controlled by the commitment engine; queued/send/delivered/unknown statuses are distinct.\n\nYou can change permissions in Android Settings and export/reset local records in You. Uninstalling may remove access to the private encryption key; keep a private backup if you want your history. Goal agreement closure can request friend acknowledgement, but Android uninstall is never blocked."
        }) })
    }
}
