package `in`.gritfit.companion

import android.Manifest
import android.os.Bundle
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class SmsSetupActivity:ComponentActivity() {
    private lateinit var status:TextView
    private val permissions=registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()){ results ->
        val granted=results[Manifest.permission.SEND_SMS]==true && results[Manifest.permission.RECEIVE_SMS]==true
        getSharedPreferences("gritfit_sms",MODE_PRIVATE).edit().putBoolean("enabled",granted).putBoolean("allowance_confirmed",granted).apply()
        BackgroundWork.configure(this)
        updateStatus()
    }
    override fun onCreate(savedInstanceState:Bundle?) {
        super.onCreate(savedInstanceState)
        val layout=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(30,36,30,30)}
        fun paragraph(value:String){layout.addView(TextView(this).apply{text=value;textSize=16f;setPadding(0,12,0,12)})}
        paragraph("Your friend needs no Gritfit app")
        paragraph("You can have more than one accepted agreement. Each message and reply belongs to the selected agreement. On dual-SIM phones, choose the default SMS SIM in Android settings before enabling sending.")
        paragraph("Gritfit uses this phone's SIM to send only prepared accepted agreement messages to your chosen friend. Your carrier may charge for SMS. This app cannot guarantee a free SMS allowance. Your friend's JOIN/CLOSE/STOP/DONE reply uses their own SMS plan and may cost them; agree with them before enabling.")
        paragraph("Receive-SMS permission checks NEW incoming messages only for the chosen friend's exact GFIT JOIN/CLOSE/STOP/DONE reply code. Unrelated messages are immediately discarded, never stored or logged. Gritfit does not read your SMS history.")
        paragraph("Short updates generally use one SMS. A complete agreement invitation may use up to six parts so no accepted terms are silently cut off. The app can preview the actual part count before sending.")
        val allowance=CheckBox(this).apply{text="My selected SIM includes SMS. I agree that a full invitation can use up to six SMS parts, and every part uses my carrier allowance."};layout.addView(allowance)
        layout.addView(Button(this).apply{text="Enable with Android permission";setOnClickListener {
            if(!allowance.isChecked){status.text="Confirm the SIM allowance and the above message access first.";return@setOnClickListener}
            permissions.launch(arrayOf(Manifest.permission.SEND_SMS,Manifest.permission.RECEIVE_SMS))
        }})
        status=TextView(this).apply{setPadding(0,16,0,16)};layout.addView(status)
        layout.addView(Button(this).apply{text="Disable friend SMS";setOnClickListener{getSharedPreferences("gritfit_sms",MODE_PRIVATE).edit().putBoolean("enabled",false).putBoolean("allowance_confirmed",false).apply();updateStatus()}})
        layout.addView(Button(this).apply{text="Return to Gritfit";setOnClickListener{finish()}})
        setContentView(ScrollView(this).apply{addView(layout)});updateStatus()
    }
    private fun updateStatus(){BackgroundWork.configure(this);lifecycleScope.launch {status.text=try{val capability=AccountabilitySms.capability(this@SmsSetupActivity);withContext(Dispatchers.IO){LocalWorkspace(this@SmsSetupActivity).device("/device/sms-capability",capability)};if(capability.optBoolean("enabled")&&capability.optBoolean("sim_available"))"Phone SMS is enabled. Only eligible, agreed messages can send." else "SMS is disabled or the selected SIM is not ready."}catch(_:Exception){"SMS setup can finish after creating your local profile and pledge."}}}
}
