package `in`.gritfit.companion

import android.content.Context
import android.media.AudioManager
import android.app.NotificationManager
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import java.util.Locale
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.coroutines.resume

/** Optional spoken reminders use the explicitly configured voice, with a device fallback. */
object OfflineReminderVoice {
    private fun allowed(context:Context)=runCatching {
        ReminderVoicePolicy.maySpeak(
            !context.getSystemService(android.app.KeyguardManager::class.java).isKeyguardLocked,
            context.getSystemService(AudioManager::class.java).ringerMode==AudioManager.RINGER_MODE_NORMAL,
            context.getSystemService(NotificationManager::class.java).currentInterruptionFilter==NotificationManager.INTERRUPTION_FILTER_ALL)
    }.getOrDefault(false)
    suspend fun speak(context: Context, text: String) = withContext(Dispatchers.Main) {
        if (text.isBlank() || !allowed(context)) return@withContext
        val savedVoice=context.getSharedPreferences("gritfit_voice",Context.MODE_PRIVATE)
        if(WorkspaceMode.local(context) && speakGnani(context,text,savedVoice.getString("gender","female").orEmpty(),savedVoice.getString("style","warm").orEmpty()))return@withContext
        var engine: TextToSpeech? = null
        try {
            val initialized = withTimeoutOrNull(5000) {
                suspendCancellableCoroutine<Boolean> { continuation ->
                    engine = TextToSpeech(context) { code -> if (continuation.isActive) continuation.resume(code == TextToSpeech.SUCCESS) }
                }
            } == true
            if (!initialized || !allowed(context)) return@withContext
            val tts = engine ?: return@withContext
            val preferences=context.getSharedPreferences("gritfit_voice",Context.MODE_PRIVATE)
            val gender=preferences.getString("gender","female")
            val candidates=tts.voices?.filter { !it.isNetworkConnectionRequired && it.locale.language=="en" }.orEmpty()
            val voiceId=preferences.getString("voice_id","").orEmpty()
            val chosen=ReminderVoicePolicy.choose(candidates.map { it.name },voiceId,gender.orEmpty())
            val offline=candidates.firstOrNull { it.name==chosen } ?: return@withContext
            if (tts.setVoice(offline) != TextToSpeech.SUCCESS) return@withContext
            val energetic=preferences.getString("style","warm")=="energetic"
            tts.setSpeechRate(if(energetic)1.02f else .94f)
            tts.setPitch(1.0f)
            withTimeoutOrNull(20000) {
                suspendCancellableCoroutine<Unit> { continuation ->
                    val completed = AtomicBoolean(false)
                    val handler=android.os.Handler(android.os.Looper.getMainLooper())
                    var guard:Runnable?=null
                    fun finished() {
                        guard?.let { handler.removeCallbacks(it) }
                        if (completed.compareAndSet(false,true) && continuation.isActive) continuation.resume(Unit)
                    }
                    guard=object:Runnable {
                        override fun run() {
                            if(completed.get())return
                            if(!allowed(context)){tts.stop();finished()} else handler.postDelayed(this,80)
                        }
                    }
                    tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) {}
                        override fun onDone(utteranceId: String?) { finished() }
                        @Deprecated("Required platform callback")
                        override fun onError(utteranceId: String?) { finished() }
                        override fun onError(utteranceId: String?, errorCode: Int) { finished() }
                    })
                    continuation.invokeOnCancellation { guard?.let { handler.removeCallbacks(it) };tts.stop() }
                    if(!allowed(context)){finished();return@suspendCancellableCoroutine}
                    handler.post(checkNotNull(guard))
                    if (tts.speak(SpokenValues.normalize(text.take(400)),TextToSpeech.QUEUE_FLUSH,null,"gritfit-reminder") == TextToSpeech.ERROR) finished()
                }
            }
        } finally { engine?.stop(); engine?.shutdown() }
    }

    private suspend fun speakGnani(context:Context,text:String,gender:String,style:String):Boolean {
        var assistant:GnaniAssistant?=null
        return try {
            if(!GnaniSecrets(context).configured() || NativeReadiness.definitelyOffline(context))return false
            withTimeoutOrNull(25000) {
                suspendCancellableCoroutine<Boolean> { continuation ->
                    val completed=AtomicBoolean(false)
                    var started=false
                    fun finish(ok:Boolean){if(completed.compareAndSet(false,true)&&continuation.isActive)continuation.resume(ok)}
                    assistant=GnaniAssistant(context){event ->
                        if(event.optString("source")=="tts")when(event.optString("status")){
                            "speaking"->started=true
                            "speech_done"->if(started)finish(true)
                            "error"->finish(false)
                        }
                    }
                    continuation.invokeOnCancellation { assistant?.stopSpeaking() }
                    assistant?.speak(text.take(400),gender,style,allowPlayback={allowed(context)}){_,error->if(error!=null)finish(false)}
                }
            } ?: false
        } finally {assistant?.close()}
    }
}
