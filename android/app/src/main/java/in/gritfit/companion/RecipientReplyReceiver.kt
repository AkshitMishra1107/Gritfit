package `in`.gritfit.companion

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.provider.Telephony
import org.json.JSONObject
import java.util.concurrent.Executors

/** New GFIT replies only; no SMS history access and no unrelated body persistence. */
class RecipientReplyReceiver:BroadcastReceiver() {
    companion object { private val executor=Executors.newSingleThreadExecutor() }
    override fun onReceive(context:Context,intent:Intent) {
        if(intent.action!=Telephony.Sms.Intents.SMS_RECEIVED_ACTION || !WorkspaceMode.local(context) ||
            !context.getSharedPreferences("gritfit_sms",Context.MODE_PRIVATE).getBoolean("enabled",false))return
        val messages=runCatching{Telephony.Sms.Intents.getMessagesFromIntent(intent)}.getOrNull() ?: return
        if(messages.isEmpty())return
        val phone=messages[0].originatingAddress ?: return
        if(messages.any { it.originatingAddress!=phone })return
        val text=SmsReplyPolicy.command(messages.joinToString(""){it.messageBody.orEmpty()}) ?: return
        val pending=goAsync()
        executor.execute { try {
            val workspace=LocalWorkspace(context);val config=workspace.device("/device/sms-config")
            val groups=config.optJSONArray("groups")
            val known=SmsReplyPolicy.samePhone(config.optString("phone"),phone) || (0 until (groups?.length() ?: 0)).any { i -> val g=groups!!.getJSONObject(i);SmsReplyPolicy.samePhone(g.optString("recipient_phone",g.optString("phone")),phone) }
            if(config.optBoolean("enabled") && known) {
                workspace.device("/device/recipient-reply",JSONObject().put("phone",phone).put("text",text).put("sender",phone).put("body",text))
            }
        }catch(_:Exception){}finally{pending.finish()} }
    }
}
