package `in`.gritfit.companion

import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.media.AudioFocusRequest
import android.media.AudioAttributes
import android.media.AudioFormat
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
    private val waiting=mutableListOf<()->Unit>()
    private var initializing=false
    @Volatile private var activeUtterance=""
    private val speechRequests=VoiceRequestPolicy()
    private val recognitionRequests=VoiceRequestPolicy()
    private var pcm16=true
    private var sampleRate=24000
    private var channels=1
    private var synthesisFrames=0L
    @Volatile private var playbackAt=0L
    private val levels=mutableListOf<Pair<Long,Double>>()
    private val playbackHandler=android.os.Handler(android.os.Looper.getMainLooper())
    private val levelTick=object:Runnable {
        override fun run() {
            if(activeUtterance.isBlank() || playbackAt==0L)return
            val elapsed=android.os.SystemClock.elapsedRealtime()-playbackAt
            val level=synchronized(levels) {
                val point=levels.lastOrNull { it.first<=elapsed }
                point?.second ?: 0.0
            }
            event(JSONObject().put("status","speech_level").put("source","tts").put("level",level).put("alignment","approximate_audio"))
            playbackHandler.postDelayed(this,80)
        }
    }
    private val audio=context.getSystemService(AudioManager::class.java)
    private val focus=AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
        .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
        .setOnAudioFocusChangeListener { change -> if(change<0) { stop();stopSpeaking();emit("interrupted") } }.build()
    private var listening=false
    fun status()=JSONObject().put("speech_available",SpeechRecognizer.isRecognitionAvailable(context))
        .put("recognition_may_use_network",true).put("tts_ready",ready).put("voices",JSONArray(tts?.voices?.filter { !it.isNetworkConnectionRequired && it.locale.language=="en" }?.map { JSONObject().put("id",it.name).put("language",it.locale.toLanguageTag()).put("quality",it.quality).put("latency",it.latency).put("offline",true) } ?: emptyList<JSONObject>()))
    private fun initialize(done:()->Unit) {
        if(ready){done();return}
        waiting.add(done)
        if(initializing)return
        initializing=true
        tts?.shutdown()
        tts=TextToSpeech(context) { code ->
            ready=code==TextToSpeech.SUCCESS;initializing=false
            val actions=waiting.toList();waiting.clear();actions.forEach { it() }
        }
    }
    fun catalog(answer:(JSONObject?,String?)->Unit) { initialize { if(ready)answer(status(),null) else answer(null,"The installed English voice service could not start.") } }
    fun start() {
        check(SpeechRecognizer.isRecognitionAvailable(context)){"Install or enable an Android speech recognition service. Text replies remain available."}
        val generation=recognitionRequests.next()
        stopSpeaking();audio.requestAudioFocus(focus);recognizer?.destroy()
        recognizer=SpeechRecognizer.createSpeechRecognizer(context).also { r ->
            r.setRecognitionListener(object:RecognitionListener {
                override fun onReadyForSpeech(params:Bundle?){if(!recognitionRequests.current(generation))return;listening=true;emit("listening")}
                override fun onBeginningOfSpeech(){}
                override fun onRmsChanged(rmsdB:Float){if(recognitionRequests.current(generation)&&listening)event(JSONObject().put("status","input_level").put("level",((rmsdB+2f)/12f).coerceIn(0f,1f)))}
                override fun onBufferReceived(buffer:ByteArray?){}
                override fun onEndOfSpeech(){if(!recognitionRequests.current(generation))return;listening=false;emit("processing")}
                override fun onError(error:Int){if(!recognitionRequests.current(generation))return;recognitionRequests.next();listening=false;audio.abandonAudioFocusRequest(focus);event(JSONObject().put("status","error").put("error",when(error){SpeechRecognizer.ERROR_NO_MATCH,SpeechRecognizer.ERROR_SPEECH_TIMEOUT->"I didn't catch that. Tap and try again, or use text.";SpeechRecognizer.ERROR_NETWORK,SpeechRecognizer.ERROR_NETWORK_TIMEOUT->"Your Android speech service is unavailable offline. Try text or check its offline language settings.";SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS->"Microphone permission is required for talking.";else->"Speech recognition could not finish. Please try again."}))}
                override fun onResults(results:Bundle?){if(!recognitionRequests.current(generation))return;recognitionRequests.next();listening=false;audio.abandonAudioFocusRequest(focus);val text=results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull().orEmpty().take(1000);event(JSONObject().put("status",if(text.isBlank())"stopped" else "result").put("text",text).put("review_required",true))}
                override fun onPartialResults(partialResults:Bundle?){if(!recognitionRequests.current(generation))return;val text=partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull().orEmpty().take(1000);event(JSONObject().put("status","partial").put("text",text))}
                override fun onEvent(eventType:Int,params:Bundle?){}
            })
            r.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE,"en-IN").putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS,true)
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true).putExtra(RecognizerIntent.EXTRA_MAX_RESULTS,1))
        }
    }
    fun stop(){recognitionRequests.next();recognizer?.cancel();listening=false;audio.abandonAudioFocusRequest(focus);emit("stopped")}
    fun finishListening(){if(listening){listening=false;recognizer?.stopListening();emit("processing")}}
    private fun emit(state:String){event(JSONObject().put("status",state))}
    fun speak(text:String,gender:String,style:String,voiceId:String?=null,answer:(JSONObject?,String?)->Unit) {
        require(text.isNotBlank() && text.length<=1200){"Choose a coach reply of at most 1,200 characters."}
        recognitionRequests.next();recognizer?.cancel();listening=false
        val generation=speechRequests.next()
        fun run(){
            if(!speechRequests.current(generation)){answer(null,"Speech was stopped.");return}
            val engine=tts
            if(!ready || engine==null){answer(null,"No installed offline English voice is available. Text remains available.");return}
            val available=engine.voices?.filter { !it.isNetworkConnectionRequired && it.locale.language=="en" }.orEmpty()
            if(available.isEmpty()){answer(null,"Install an offline English voice in Android's text-to-speech settings.");return}
            // Android's Voice API does not expose gender. Explicitly named voices
            // are preferred when present; otherwise report the actual fallback.
            val desired=gender.lowercase()
            val chosen=if(voiceId!=null) available.firstOrNull { it.name==voiceId } else available.firstOrNull { voice ->
                val name=voice.name.lowercase();if(desired=="female") name.contains("female") else name.contains("male") && !name.contains("female")
            }
            if(chosen==null){answer(null,if(voiceId!=null)"That voice is no longer installed. Preview and choose an available voice." else "Your phone does not label an offline voice with that gender. Open voice choices and select an actual installed voice.");return}
            if(engine.setVoice(chosen)!=TextToSpeech.SUCCESS){answer(null,"The selected device voice could not start.");return}
            engine.setSpeechRate(if(style.lowercase()=="energetic")1.02f else .94f)
            engine.setPitch(1.0f)
            audio.requestAudioFocus(focus)
            val utterance="gritfit-coach-"+System.nanoTime()
            playbackHandler.removeCallbacks(levelTick);playbackAt=0L
            synchronized(levels) { levels.clear();synthesisFrames=0L }
            activeUtterance=utterance
            engine.setOnUtteranceProgressListener(object:UtteranceProgressListener(){
                override fun onStart(utteranceId:String?){if(utteranceId!=activeUtterance)return;playbackAt=android.os.SystemClock.elapsedRealtime();playbackHandler.post(levelTick);event(JSONObject().put("status","speaking").put("source","tts"))}
                override fun onDone(utteranceId:String?){if(utteranceId!=activeUtterance)return;activeUtterance="";playbackAt=0L;playbackHandler.removeCallbacks(levelTick);audio.abandonAudioFocusRequest(focus);event(JSONObject().put("status","speech_done").put("source","tts"))}
                override fun onBeginSynthesis(id:String?,sampleRate:Int,audioFormat:Int,channelCount:Int){
                    if(id!=activeUtterance)return
                    pcm16=audioFormat==AudioFormat.ENCODING_PCM_16BIT
                    this@CoachVoice.sampleRate=maxOf(1,sampleRate);channels=maxOf(1,channelCount)
                }
                override fun onRangeStart(id:String?,start:Int,end:Int,frame:Int){if(id==activeUtterance)event(JSONObject().put("status","speech_range").put("source","tts").put("start",start).put("end",end).put("frame",frame))}
                override fun onAudioAvailable(id:String?,buffer:ByteArray){
                    if(id!=activeUtterance || !pcm16 || buffer.size<2)return
                    var sum=0.0;var n=0;var i=0
                    while(i+1<buffer.size){val sample=((buffer[i].toInt() and 255) or (buffer[i+1].toInt() shl 8)).toShort().toDouble()/32768;sum+=sample*sample;n++;i+=2}
                    val level=(kotlin.math.sqrt(sum/maxOf(1,n))*5).coerceIn(0.0,1.0)
                    synchronized(levels) {
                        if(levels.size<3000)levels.add((synthesisFrames*1000/sampleRate) to level)
                        synthesisFrames+=n/channels
                    }
                }
                @Deprecated("Android callback") override fun onError(utteranceId:String?){
                    if(utteranceId!=activeUtterance)return
                    activeUtterance="";playbackAt=0L;playbackHandler.removeCallbacks(levelTick);audio.abandonAudioFocusRequest(focus)
                    event(JSONObject().put("status","error").put("source","tts").put("error","The installed voice could not finish speaking."))
                }
            })
            val result=engine.speak(SpokenValues.normalize(text),TextToSpeech.QUEUE_FLUSH,null,utterance)
            if(result!=TextToSpeech.SUCCESS){stopSpeaking();answer(null,"Your installed voice could not play this reply.");return}
            answer(JSONObject().put("voice_id",chosen.name).put("voice_style",style).put("requested_gender",gender)
                .put("gender_guaranteed",false).put("offline",true),null)
        }
        initialize { run() }
    }
    fun stopSpeaking(){speechRequests.next();activeUtterance="";playbackAt=0L;playbackHandler.removeCallbacks(levelTick);synchronized(levels){levels.clear()};tts?.stop();audio.abandonAudioFocusRequest(focus);event(JSONObject().put("status","speech_done").put("source","tts"))}
    fun close(){speechRequests.next();recognitionRequests.next();playbackHandler.removeCallbacks(levelTick);playbackAt=0L;recognizer?.cancel();recognizer?.destroy();recognizer=null;tts?.stop();tts?.shutdown();tts=null;waiting.clear();initializing=false;activeUtterance="";audio.abandonAudioFocusRequest(focus);ready=false;listening=false}
}
