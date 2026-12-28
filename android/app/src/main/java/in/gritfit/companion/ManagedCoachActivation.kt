package `in`.gritfit.companion

import android.app.AlertDialog
import android.widget.CheckBox
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import org.json.JSONObject

/** Context consent is the explicit activation tap; microphone sharing is a separate opt-in. */
internal object ManagedCoachActivation {
    fun show(activity:ComponentActivity,assistant:GnaniAssistant,answer:(JSONObject?,String?)->Unit):AlertDialog {
        val density=activity.resources.displayMetrics.density
        val layout=LinearLayout(activity).apply { orientation=LinearLayout.VERTICAL;setPadding((24*density).toInt(),0,(24*density).toInt(),0) }
        layout.addView(TextView(activity).apply {
            text="Activate shares your questions and relevant plan context through Gritfit's Cloudflare relay with Gnani for contextual AI. Spoken replies also share reply text. Photos, phone/UPI details, SMS bodies and your saved private motivation are excluded.\n\nNo signup, API key or card is needed. The service uses a finite shared free Gnani allowance, with up to 10 requests per phone each day and additional shared limits. It may pause when limits or free allocation run out. There is no paid fallback. Offline coaching remains available."
            textSize=16f
        })
        val stt=CheckBox(activity).apply {
            text="Also allow cloud tap-to-talk: send recordings of up to 25 seconds through the relay to Gnani for transcription. Temporary audio is deleted from this phone after use."
            isChecked=false;minHeight=(72*density).toInt();layout.addView(this)
        }
        var answered=false
        fun complete(result:JSONObject?,error:String?) { if(!answered){answered=true;answer(result,error)} }
        return AlertDialog.Builder(activity).setTitle("Activate your free private coach?").setView(ScrollView(activity).apply { addView(layout) })
            .setPositiveButton("Activate") { _,_->
                activity.lifecycleScope.launch {
                    try { complete(assistant.activateManaged(stt.isChecked),null) }
                    catch(e:Exception) {
                        if(e is CancellationException)throw e
                        complete(null,e.message ?: "The free coach service could not be activated. Offline coaching remains available.")
                    }
                }
            }
            .setNegativeButton("Use offline coach") { _,_->complete(JSONObject().put("activated",false),null) }
            .setOnCancelListener { complete(JSONObject().put("activated",false),null) }
            .show()
    }
}
