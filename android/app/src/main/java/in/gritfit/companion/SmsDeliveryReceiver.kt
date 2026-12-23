package `in`.gritfit.companion

import android.app.Activity
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import org.json.JSONObject
import java.util.concurrent.Executors

class SmsDeliveryReceiver:BroadcastReceiver() {
    companion object { private val executor=Executors.newSingleThreadExecutor() }
    override fun onReceive(context:Context,intent:Intent) {
        val id=intent.getStringExtra("id")?.takeIf { it.length in 1..180 } ?: return
        val action=intent.action?.takeIf { it in setOf("gritfit.sms.SENT","gritfit.sms.DELIVERED") } ?: return
        val result=resultCode
        val pending=goAsync()
        executor.execute { try {
            if(WorkspaceMode.local(context))LocalWorkspace(context).device("/device/pledge-alerts/receipt",JSONObject().put("id",id)
                .put("status",if(result==Activity.RESULT_OK){if(action.endsWith("DELIVERED"))"delivered" else "sent"}else "failed"))
        }catch(_:Exception){}finally{pending.finish()} }
    }
}
