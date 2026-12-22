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

/** Optional installed offline system voice. No cloned voice, network synthesis or paid API. */
object OfflineReminderVoice {
    suspend fun speak(context: Context, text: String) = withContext(Dispatchers.Main) {
        if (text.isBlank() || context.getSystemService(AudioManager::class.java).ringerMode != AudioManager.RINGER_MODE_NORMAL) return@withContext
        if (context.getSystemService(NotificationManager::class.java).currentInterruptionFilter != NotificationManager.INTERRUPTION_FILTER_ALL) return@withContext
        var engine: TextToSpeech? = null
        try {
            val initialized = withTimeoutOrNull(5000) {
                suspendCancellableCoroutine<Boolean> { continuation ->
                    engine = TextToSpeech(context) { code -> if (continuation.isActive) continuation.resume(code == TextToSpeech.SUCCESS) }
                }
            } == true
            if (!initialized) return@withContext
            val tts = engine ?: return@withContext
            val offline = tts.voices?.filter { !it.isNetworkConnectionRequired }
                ?.firstOrNull { it.locale.language == Locale.getDefault().language }
                ?: tts.voices?.firstOrNull { !it.isNetworkConnectionRequired && it.locale.language == "en" }
                ?: return@withContext
            if (tts.setVoice(offline) != TextToSpeech.SUCCESS) return@withContext
            withTimeoutOrNull(20000) {
                suspendCancellableCoroutine<Unit> { continuation ->
                    val completed = AtomicBoolean(false)
                    fun finished() { if (completed.compareAndSet(false,true) && continuation.isActive) continuation.resume(Unit) }
                    tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) {}
                        override fun onDone(utteranceId: String?) { finished() }
                        @Deprecated("Required platform callback")
                        override fun onError(utteranceId: String?) { finished() }
                        override fun onError(utteranceId: String?, errorCode: Int) { finished() }
                    })
                    continuation.invokeOnCancellation { tts.stop() }
                    if (tts.speak(text.take(400),TextToSpeech.QUEUE_FLUSH,null,"gritfit-reminder") == TextToSpeech.ERROR) finished()
                }
            }
        } finally { engine?.stop(); engine?.shutdown() }
    }
}
