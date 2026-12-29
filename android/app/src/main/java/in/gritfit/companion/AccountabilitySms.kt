package `in`.gritfit.companion

import android.Manifest
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.telephony.SmsManager
import android.telephony.TelephonyManager
import org.json.JSONObject

/** Phone-SIM transport only. Caller JavaScript never supplies recipients or bodies. */
object AccountabilitySms {
    fun capability(context:Context):JSONObject {
        val preferences=context.getSharedPreferences("gritfit_sms",Context.MODE_PRIVATE)
        val permission=context.checkSelfPermission(Manifest.permission.SEND_SMS)==PackageManager.PERMISSION_GRANTED && context.checkSelfPermission(Manifest.permission.RECEIVE_SMS)==PackageManager.PERMISSION_GRANTED
        val sim=runCatching { context.getSystemService(TelephonyManager::class.java).simState==TelephonyManager.SIM_STATE_READY }.getOrDefault(false)
        return JSONObject().put("enabled",preferences.getBoolean("enabled",false))
            .put("permission_granted",permission).put("sim_available",sim).put("allowance_confirmed",preferences.getBoolean("allowance_confirmed",false)).put("default_sms_subscription_id",android.telephony.SubscriptionManager.getDefaultSmsSubscriptionId())
    }
    fun process(context:Context):Int {
        if(!WorkspaceMode.local(context))return 0
        val workspace=LocalWorkspace(context)
        val capability=capability(context)
        workspace.device("/device/sms-capability",capability)
        if(!capability.getBoolean("enabled") || !capability.getBoolean("permission_granted") || !capability.getBoolean("sim_available") || !capability.getBoolean("allowance_confirmed"))return 0
        val queue=workspace.device("/device/pledge-alerts")
        val messages=queue.getJSONArray("alerts")
        queue.optString("next_due_at").takeIf { it.isNotBlank() }?.let { BackgroundWork.scheduleSms(context,it) }
        val preferences=context.getSharedPreferences("gritfit_sms_receipts",Context.MODE_PRIVATE)
        var count=0
        synchronized(this) {
            for(i in 0 until minOf(messages.length(),3)) {
                val message=messages.getJSONObject(i);val id=message.getString("id")
                require(id.length in 1..180)
                if(preferences.getBoolean(id,false))continue
                val current=capability(context)
                if(!current.getBoolean("enabled") || !current.getBoolean("permission_granted") || !current.getBoolean("sim_available") || !current.getBoolean("allowance_confirmed"))break
                val authorized=workspace.device("/device/pledge-alerts/authorize",JSONObject().put("id",id))
                if(!authorized.optBoolean("allowed"))continue
                val phone=authorized.getString("phone");val body=authorized.getString("message")
                if(!phone.matches(Regex("[+][1-9][0-9]{7,14}")) || body.isBlank() || body.length>1000) {
                    workspace.device("/device/pledge-alerts/receipt",JSONObject().put("id",id).put("status","failed").put("error","The prepared recipient or message is invalid."));continue
                }
                val manager=SmsManager.getDefault()
                val parts=manager.divideMessage(body)
                if(parts.size !in 1..SmsPartsPolicy.MAX_PARTS || parts.size>authorized.optInt("max_parts",SmsPartsPolicy.MAX_PARTS)) {
                    workspace.device("/device/pledge-alerts/receipt",JSONObject().put("id",id).put("status","failed").put("error","This message exceeds six carrier SMS parts. Review the agreement terms."));continue
                }
                // Persist before sending. A crash creates an honest unknown state,
                // not a duplicate retry which could send/charge twice.
                check(preferences.edit().putBoolean(id,true).commit())
                workspace.device("/device/pledge-alerts/receipt",JSONObject().put("id",id).put("status","unknown"))
                if(context.checkSelfPermission(Manifest.permission.SEND_SMS)!=PackageManager.PERMISSION_GRANTED || !context.getSharedPreferences("gritfit_sms",Context.MODE_PRIVATE).getBoolean("enabled",false))continue
                val sent=ArrayList<PendingIntent>();val delivered=ArrayList<PendingIntent>()
                preferences.edit().putInt(id+":parts",parts.size).commit()
                for(part in parts.indices) {
                    sent.add(SmsDeliveryReceiver.callback(context,id,part,parts.size,false))
                    delivered.add(SmsDeliveryReceiver.callback(context,id,part,parts.size,true))
                }
                try {
                    manager.sendMultipartTextMessage(phone,null,parts,sent,delivered);count++
                }catch(_:Exception){workspace.device("/device/pledge-alerts/receipt",JSONObject().put("id",id).put("status","failed").put("error","The phone SIM could not send the message. Check permissions and the default SMS SIM."))}
            }
        }
        return count
    }
}
