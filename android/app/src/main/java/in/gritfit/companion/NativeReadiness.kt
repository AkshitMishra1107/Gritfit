package `in`.gritfit.companion

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import org.json.JSONObject

/** Read-only phone readiness. Never asks for permission, probes an endpoint, or sends a message. */
object NativeReadiness {
    /** Absence is known offline; a missing service/error is unknown, not a reason to block. */
    fun definitelyOffline(context:Context):Boolean=runCatching {
        val manager=context.getSystemService(ConnectivityManager::class.java) ?: return@runCatching false
        manager.activeNetwork==null
    }.getOrDefault(false)

    fun snapshot(context:Context,speech:JSONObject,gnani:JSONObject,sms:JSONObject,local:Boolean):JSONObject {
        fun granted(permission:String)=context.checkSelfPermission(permission)==PackageManager.PERMISSION_GRANTED
        val networkState=runCatching {
            val manager=context.getSystemService(ConnectivityManager::class.java)
            val network=manager.activeNetwork
            val capabilities=network?.let { manager.getNetworkCapabilities(it) }
            NativeReadinessPolicy.network(network!=null,
                capabilities?.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)==true,
                capabilities?.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)==true)
        }.getOrDefault("unknown")
        val worker=context.getSharedPreferences("gritfit_worker",Context.MODE_PRIVATE)
        val send=granted(Manifest.permission.SEND_SMS)
        val receive=granted(Manifest.permission.RECEIVE_SMS)
        val defaultSim=sms.optInt("default_sms_subscription_id",-1)>=0
        val configured=local && gnani.optBoolean("configured",false)
        val voices=speech.optJSONArray("voices")?.length() ?: 0
        val remaining=NativeReadinessPolicy.remaining(
            gnani.optJSONObject("caps")?.optInt("daily_requests",0) ?: 0,
            gnani.optJSONObject("usage")?.optInt("requests",0) ?: 0)
        return JSONObject()
            .put("network",JSONObject().put("state",networkState).put("endpoint_verified",false))
            .put("notifications",JSONObject().put("allowed",ReminderNotifications.allowed(context))
                .put("reminders_enabled",worker.getBoolean("reminders_enabled",false))
                .put("exact_alarms_allowed",runCatching { ScheduleAlarms.exactAllowed(context) }.getOrDefault(false))
                .put("timing_guaranteed",false))
            .put("microphone",JSONObject().put("permission_granted",granted(Manifest.permission.RECORD_AUDIO))
                .put("device_recognition_available",speech.optBoolean("speech_available",false))
                .put("device_recognition_may_use_network",true)
                .put("cloud_transcription_enabled",configured && gnani.optBoolean("cloud_stt_enabled",false)))
            .put("voice",JSONObject().put("offline_state",NativeReadinessPolicy.offlineVoice(speech.optBoolean("tts_ready",false),voices))
                .put("offline_english_voices",voices).put("cloud_configured",configured)
                .put("cloud_live_verified",configured && gnani.optBoolean("live_verified",false)))
            .put("camera",JSONObject().put("available",context.packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY))
                .put("permission_granted",granted(Manifest.permission.CAMERA)))
            .put("sms",JSONObject().put("enabled",sms.optBoolean("enabled",false))
                .put("send_permission",send).put("receive_permission",receive)
                .put("sim_ready",sms.optBoolean("sim_available",false)).put("default_sim_selected",defaultSim)
                .put("allowance_confirmed",sms.optBoolean("allowance_confirmed",false))
                .put("ready",NativeReadinessPolicy.smsReady(sms.optBoolean("enabled",false),send,receive,
                    sms.optBoolean("sim_available",false),defaultSim,sms.optBoolean("allowance_confirmed",false)))
                .put("carrier_delivery_verified",false))
            .put("cloud",JSONObject().put("configured",configured).put("managed",local && gnani.optBoolean("managed_available",false))
                .put("live_verified",configured && gnani.optBoolean("live_verified",false))
                .put("blocked",gnani.optString("blocked_reason").takeIf { it in setOf("authentication","payment_or_credits","quota","service_unavailable") } ?: "")
                .put("local_requests_remaining",remaining).put("local_request_budget_available",configured && remaining>0)
                .put("provider_balance_known",false))
    }
}

/** Plain policy shared by the read-only snapshot and JVM checks. */
object NativeReadinessPolicy {
    fun network(active:Boolean,internet:Boolean,validated:Boolean)=when {
        !active->"offline"
        internet && validated->"connected"
        else->"unvalidated"
    }
    fun offlineVoice(initialized:Boolean,voices:Int)=when {
        !initialized->"not_checked"
        voices>0->"available"
        else->"unavailable"
    }
    fun remaining(cap:Int,used:Int)=(cap.coerceAtLeast(0).toLong()-used.coerceAtLeast(0)).coerceIn(0,Int.MAX_VALUE.toLong()).toInt()
    fun smsReady(enabled:Boolean,send:Boolean,receive:Boolean,sim:Boolean,defaultSim:Boolean,allowance:Boolean)=
        enabled && send && receive && sim && defaultSim && allowance
}
