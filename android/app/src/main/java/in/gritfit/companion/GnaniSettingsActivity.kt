package `in`.gritfit.companion

import android.os.Bundle
import android.text.InputType
import android.view.View
import android.view.WindowManager
import android.widget.*
import androidx.activity.ComponentActivity

/** Credentials are entered only in this secure native screen, never in WebView. */
class GnaniSettingsActivity:ComponentActivity() {
    override fun onCreate(savedInstanceState:Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        val secrets=GnaniSecrets(this);val state=secrets.status();val density=resources.displayMetrics.density
        val layout=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL;setPadding((24*density).toInt(),(24*density).toInt(),(24*density).toInt(),(24*density).toInt()) }
        fun text(value:String,size:Float=16f)=TextView(this).apply { text=value;textSize=size;setPadding(0,12,0,12);layout.addView(this) }
        fun check(label:String,checked:Boolean)=CheckBox(this).apply { text=label;isChecked=checked;minHeight=(56*density).toInt();layout.addView(this) }
        text("Gnani natural coach",26f)
        text("Use your own verified free Gnani allocation for Evon conversations, Timbre voices and optional Prisma transcription. Free credits are finite. This app never adds a card, enables billing, tops up or switches to a paid provider. Check your account in Gnani before enabling; local limits cannot prove that credits remain.")
        val status=text(if(state.optBoolean("live_verified"))"A live request has succeeded on this phone." else "No successful live connection has been verified on this phone.")
        if(state.optString("blocked_reason").isNotBlank())text("Gnani stopped after an authentication, payment or quota response. Check the account before explicitly reconnecting.")
        text("API key — leave blank to keep the saved key")
        val key=EditText(this).apply {
            isSingleLine=true
            inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            transformationMethod=android.text.method.PasswordTransformationMethod.getInstance()
            hint=if(state.optBoolean("key_present"))"Saved encrypted key" else "Paste your Gnani API key"
            importantForAutofill=View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
            layout.addView(this)
        }
        val enable=check("Enable Gnani on this phone",state.optBoolean("enabled"))
        val context=check("Share my questions and relevant plan context with Gnani. Photos, phone/UPI details, SMS bodies and my saved private motivation are excluded.",state.optBoolean("context_consent"))
        val free=check("I checked my Gnani account: this key has free credits available, with billing and automatic top-up disabled.",state.optBoolean("free_allocation_confirmed"))
        val stt=check("Allow cloud tap-to-talk: share a recording of up to 25 seconds with Gnani for transcription. Temporary audio is deleted after use.",state.optBoolean("cloud_stt_enabled"))
        text("Daily request cap (1–120, shared by chat, speech and transcription; 60 allows at most 20 three-request spoken turns)")
        val cap=EditText(this).apply { inputType=InputType.TYPE_CLASS_NUMBER;setText(state.getJSONObject("caps").optInt("daily_requests",GnaniPolicy.DEFAULT_DAILY_REQUESTS).toString());layout.addView(this) }
        val usage=state.getJSONObject("usage")
        text("Reserved today: ${usage.optInt("requests")} requests; ${usage.optInt("input_chars")} input characters; ${usage.optInt("output_tokens_reserved")} output tokens; ${usage.optInt("speech_chars")} speech characters; ${usage.optInt("stt_seconds")} recording seconds.")
        text("Additional daily caps: 100,000 input characters, 8,000 reserved output tokens, 20,000 speech characters and 600 transcription seconds. Per request: 14,000 input characters, 384 output tokens, 1,800 speech characters or a 25-second recording. Failed and cancelled requests keep their reservation because they may have used credits. These counters are not a provider balance.",14f)
        text("Voice choices: warm male Shlok, warm female Poorvi, energetic female Trupti, energetic male Pranav. Natural voices and conversations need internet.",14f)
        layout.addView(Button(this).apply { text="Save / explicitly reconnect";setOnClickListener {
            try { secrets.save(key.text.toString().trim(),enable.isChecked,context.isChecked,free.isChecked,stt.isChecked,cap.text.toString().toIntOrNull() ?: 0);key.text.clear();status.text="Saved. No connection test or provider request has been made." }
            catch(e:Exception) { status.text=e.message ?: "The settings could not be saved." }
        } })
        layout.addView(Button(this).apply { text="Remove key and disable Gnani";setOnClickListener { secrets.forget();key.text.clear();enable.isChecked=false;status.text="The saved Gnani key was removed. Local usage reservations remain." } })
        layout.addView(Button(this).apply { text="Return to Gritfit";setOnClickListener { finish() } })
        setContentView(ScrollView(this).apply { addView(layout) })
    }
}
