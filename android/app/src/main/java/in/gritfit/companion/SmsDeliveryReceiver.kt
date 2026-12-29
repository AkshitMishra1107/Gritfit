package `in`.gritfit.companion

import android.app.Activity
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import org.json.JSONObject
import java.util.concurrent.Executors

class SmsDeliveryReceiver:BroadcastReceiver() {
    companion object {
        private val executor=Executors.newSingleThreadExecutor()
        internal fun callback(context:Context,id:String,part:Int,parts:Int,delivery:Boolean):PendingIntent {
            val kind=if(delivery)"delivered" else "sent"
            val intent=Intent(context,SmsDeliveryReceiver::class.java).setAction("gritfit.sms."+kind.uppercase())
                .setData(android.net.Uri.parse("gritfit://sms/"+android.net.Uri.encode(id)+"/"+kind+"/"+part))
                .putExtra("id",id).putExtra("part",part).putExtra("parts",parts)
            return PendingIntent.getBroadcast(context,(id+kind+part).hashCode(),intent,PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        }
    }
    override fun onReceive(context:Context,intent:Intent) {
        val id=intent.getStringExtra("id")?.takeIf { it.length in 1..180 } ?: return
        val action=intent.action?.takeIf { it in setOf("gritfit.sms.SENT","gritfit.sms.DELIVERED") } ?: return
        val result=resultCode
        val pending=goAsync()
        executor.execute { try {
            if(WorkspaceMode.local(context)) {
                val parts=intent.getIntExtra("parts",1);val part=intent.getIntExtra("part",0)
                if(parts !in 1..SmsPartsPolicy.MAX_PARTS || part !in 0 until parts)return@execute
                val prefs=context.getSharedPreferences("gritfit_sms_receipts",Context.MODE_PRIVATE)
                if(!prefs.getBoolean(id,false) || prefs.getInt(id+":parts",0)!=parts)return@execute
                val kind=if(action.endsWith("DELIVERED"))"delivered" else "sent"
                val key=id+":"+kind+":"+part
                val previous=if(prefs.contains(key))prefs.getBoolean(key,false) else null
                prefs.edit().putBoolean(key,SmsPartsPolicy.merge(previous,result==Activity.RESULT_OK)).commit()
                fun states(type:String)=(0 until parts).map { i-> val key=id+":"+type+":"+i;if(prefs.contains(key))prefs.getBoolean(key,false) else null }
                val status=SmsPartsPolicy.aggregate(states("sent"),states("delivered"))
                LocalWorkspace(context).device("/device/pledge-alerts/receipt",JSONObject().put("id",id).put("status",status).put("parts",parts))
            }
        }catch(_:Exception){}finally{pending.finish()} }
    }
}
