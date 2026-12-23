package `in`.gritfit.companion

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

/** Uses installed platform speech services, not an app-bundled paid API key. */
class CoachVoice(private val context:Context,private val event:(JSONObject)->Unit) {
    private var recognizer:SpeechRecognizer?=null
    private var tts:TextToSpeech?=null
    private var ready=false
    private var pending:(()->Unit)?=null
    private var listening=false
    fun status()=JSONObject().put("speech_available",SpeechRecognizer.isRecognitionAvailable(context))
        .put("recognition_may_use_network",true).put("tts_ready",ready).put("voices",JSONArray(tts?.voices?.filter { !it.isNetworkConnectionRequired && it.locale.language=="en" }?.map { JSONObject().put("id",it.name).put("language",it.locale.toLanguageTag()) } ?: emptyList<JSONObject>()))
    fun start() {
        check(SpeechRecognizer.isRecognitionAvailable(context)){"Install or enable an Android speech recognition service. Text replies remain available."}
        stopSpeaking();recognizer?.destroy()
        recognizer=SpeechRecognizer.createSpeechRecognizer(context).also { r ->
            r.setRecognitionListener(object:RecognitionListener {
                override fun onReadyForSpeech(params:Bundle?){listening=true;emit("listening")}
                override fun onBeginningOfSpeech(){}
                override fun onRmsChanged(rmsdB:Float){}
                override fun onBufferReceived(buffer:ByteArray?){}
                override fun onEndOfSpeech(){listening=false;emit("processing")}
                override fun onError(error:Int){listening=false;event(JSONObject().put("status","error").put("error",when(error){SpeechRecognizer.ERROR_NO_MATCH,SpeechRecognizer.ERROR_SPEECH_TIMEOUT->"I didn't catch that. Tap and try again, or use text.";SpeechRecognizer.ERROR_NETWORK,SpeechRecognizer.ERROR_NETWORK_TIMEOUT->"Your Android speech service is unavailable offline. Try text or check its offline language settings.";SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS->"Microphone permission is required for talking.";else->"Speech recognition could not finish. Please try again."}))}
                override fun onResults(results:Bundle?){listening=false;val text=results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull().orEmpty().take(1000);event(JSONObject().put("status",if(text.isBlank())"stopped" else "result").put("text",text))}
                override fun onPartialResults(partialResults:Bundle?){val text=partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull().orEmpty().take(1000);event(JSONObject().put("status","partial").put("text",text))}
                override fun onEvent(eventType:Int,params:Bundle?){}
            })
            r.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE,"en-US").putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS,true)
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true).putExtra(RecognizerIntent.EXTRA_MAX_RESULTS,1))
        }
    }
    fun stop(){recognizer?.stopListening();listening=false;emit("stopped")}
    private fun emit(state:String){event(JSONObject().put("status",state))}
    fun speak(text:String,gender:String,style:String,answer:(JSONObject?,String?)->Unit) {
        require(text.isNotBlank() && text.length<=1200){"Choose a coach reply of at most 1,200 characters."}
        fun run(){
            val engine=tts
            if(!ready || engine==null){answer(null,"No installed offline English voice is available. Text remains available.");return}
            val available=engine.voices?.filter { !it.isNetworkConnectionRequired && it.locale.language=="en" }.orEmpty()
            if(available.isEmpty()){answer(null,"Install an offline English voice in Android's text-to-speech settings.");return}
            // Android's Voice API does not expose gender. Explicitly named voices
            // are preferred when present; otherwise report the actual fallback.
            val desired=gender.lowercase()
            val chosen=available.firstOrNull { voice ->
                val name=voice.name.lowercase();if(desired=="female") name.contains("female") else name.contains("male") && !name.contains("female")
            } ?: available.sortedByDescending { it.quality }.first()
            if(engine.setVoice(chosen)!=TextToSpeech.SUCCESS){answer(null,"The selected device voice could not start.");return}
            engine.setSpeechRate(if(style.lowercase()=="energetic")1.05f else .88f)
            engine.setPitch(if(style.lowercase()=="energetic")1.06f else .98f)
            engine.setOnUtteranceProgressListener(object:UtteranceProgressListener(){
                override fun onStart(utteranceId:String?){event(JSONObject().put("status","speaking").put("source","tts"))}
                override fun onDone(utteranceId:String?){event(JSONObject().put("status","speech_done").put("source","tts"))}
                @Deprecated("Android callback") override fun onError(utteranceId:String?){event(JSONObject().put("status","error").put("source","tts").put("error","The installed voice could not finish speaking."))}
            })
            val result=engine.speak(text,TextToSpeech.QUEUE_FLUSH,null,"gritfit-coach")
            if(result!=TextToSpeech.SUCCESS){answer(null,"Your installed voice could not play this reply.");return}
            answer(JSONObject().put("voice_id",chosen.name).put("voice_style",style).put("requested_gender",gender)
                .put("gender_guaranteed",false).put("offline",true),null)
        }
        if(ready){run();return}
        check(pending==null){"Voice is starting. Try again in a moment."}
        pending={run()}
        tts?.shutdown();tts=null
        tts=TextToSpeech(context){code->ready=code==TextToSpeech.SUCCESS;val action=pending;pending=null;action?.invoke()}
    }
    fun stopSpeaking(){pending=null;tts?.stop();event(JSONObject().put("status","speech_done").put("source","tts"))}
    fun close(){recognizer?.cancel();recognizer?.destroy();recognizer=null;tts?.stop();tts?.shutdown();tts=null;pending=null;ready=false;listening=false}
}
