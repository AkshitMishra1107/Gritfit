package `in`.gritfit.companion

import android.os.Bundle
import android.text.InputType
import android.view.View
import android.view.WindowManager
import android.widget.*
import androidx.activity.ComponentActivity

/** Credentials are entered only in this secure native screen, never in WebView. */
class GnaniSettingsActivity:ComponentActivity() {
    private val managedAssistant by lazy { GnaniAssistant(this,{}) }
    private var managedDialog:android.app.AlertDialog?=null
    override fun onCreate(savedInstanceState:Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        val secrets=GnaniSecrets(this);val state=secrets.status();val density=resources.displayMetrics.density
        if(secrets.managed){managedSettings(secrets,state,density);return}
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
    private fun managedSettings(secrets:GnaniSecrets,state:org.json.JSONObject,density:Float) {
        val layout=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL;setPadding((24*density).toInt(),(24*density).toInt(),(24*density).toInt(),(24*density).toInt()) }
        fun text(value:String,size:Float=16f)=TextView(this).apply { text=value;textSize=size;setPadding(0,12,0,12);layout.addView(this) }
        fun check(label:String,checked:Boolean)=CheckBox(this).apply { text=label;isChecked=checked;minHeight=(56*density).toInt();layout.addView(this) }
        text("Your free private coach",26f)
        text("Contextual Gnani AI and four natural voices, with no signup, API key or card. Questions, relevant plan context and spoken reply text pass through Gritfit's Cloudflare relay to Gnani. Photos, phone/UPI details, SMS bodies and saved private motivation are excluded. Free service allocation is finite and shared; service can pause when a limit is reached. No billing, automatic top-up or paid provider fallback is enabled.")
        val status=text(when { state.optString("blocked_reason").isNotBlank()->"Cloud coaching is paused. Explicitly reconnect when the free service is available.";state.optBoolean("live_verified")->"A live coach request has succeeded on this phone.";state.optBoolean("configured")->"Activated. A live AI or voice connection has not been verified yet.";else->"Activate to choose what you share. Offline coaching is ready now." })
        val enable=check("Enable contextual cloud coaching",state.optBoolean("configured"))
        val context=check("Share my questions and relevant plan context through Gritfit's relay with Gnani.",state.optBoolean("context_consent"))
        val stt=check("Allow cloud tap-to-talk: share a recording of up to 25 seconds through the relay with Gnani. Temporary audio is deleted from this phone after use.",state.optBoolean("cloud_stt_enabled"))
        text("Daily request cap (1–10, shared by chat, speech and transcription; a spoken turn can use three requests)")
        val cap=EditText(this).apply { inputType=InputType.TYPE_CLASS_NUMBER;setText(state.getJSONObject("caps").optInt("daily_requests",ManagedCoachPolicy.DAILY_REQUESTS).toString());layout.addView(this) }
        val usage=state.getJSONObject("usage")
        text("Reserved today: ${usage.optInt("requests")} requests; ${usage.optInt("input_chars")} input characters; ${usage.optInt("output_tokens_reserved")} output tokens; ${usage.optInt("speech_chars")} speech characters; ${usage.optInt("stt_seconds")} recording seconds.")
        text("Local reservations include failed and cancelled requests. The service also enforces per-phone and shared limits before contacting Gnani. These counters do not measure remaining provider credits. Removing activation, reset or import keeps today's local reservations.",14f)
        text("Voices: warm male Shlok, warm female Poorvi, energetic female Trupti and energetic male Pranav. Natural voices, AI and cloud transcription need internet.",14f)
        layout.addView(Button(this).apply { text="Activate / explicitly reconnect";setOnClickListener {
            if(managedDialog?.isShowing!=true)managedDialog=ManagedCoachActivation.show(this@GnaniSettingsActivity,managedAssistant) { result,error ->
                if(error!=null)status.text=error else if(result?.optBoolean("configured")==true)recreate()
            }
        } })
        layout.addView(Button(this).apply { text="Save privacy and limits";setOnClickListener {
            try { secrets.saveManaged(enable.isChecked,context.isChecked,stt.isChecked,cap.text.toString().toIntOrNull() ?: 0);enable.isChecked=secrets.enabled();status.text="Privacy choices and local limit saved. No provider request was made." }
            catch(e:Exception) { status.text=e.message ?: "The settings could not be saved." }
        } })
        layout.addView(Button(this).apply { text="Forget activation and disable cloud coach";setOnClickListener { managedAssistant.forget();enable.isChecked=false;context.isChecked=false;stt.isChecked=false;status.text="Private activation and consent removed. Today's local reservations remain." } })
        layout.addView(Button(this).apply { text="Return to Gritfit";setOnClickListener { finish() } })
        setContentView(ScrollView(this).apply { addView(layout) })
    }
    override fun onPause() { if(BuildConfig.COACH_PROXY_URL.isNotBlank())managedAssistant.cancel();super.onPause() }
    override fun onDestroy() { managedDialog?.dismiss();if(BuildConfig.COACH_PROXY_URL.isNotBlank())managedAssistant.close();super.onDestroy() }
}
