package `in`.gritfit.companion

import android.content.Context
import android.os.Handler
import android.os.Looper
import kotlinx.coroutines.*
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.util.UUID
import java.util.concurrent.Executors
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

/** Optional managed or personal-key Gnani coach. Local rules remain the mutation authority. */
class GnaniAssistant(private val context:Context,private val event:(JSONObject)->Unit,private val http:GnaniHttp) {
    constructor(context:Context,event:(JSONObject)->Unit):this(context,event,
        if(BuildConfig.COACH_PROXY_URL.isBlank())GnaniHttp() else GnaniHttp(ManagedCoachTransport(BuildConfig.COACH_PROXY_URL)))
    private val secrets=GnaniSecrets(context)
    private val scope=CoroutineScope(SupervisorJob()+Dispatchers.IO)
    private val executor=Executors.newCachedThreadPool()
    private val main=Handler(Looper.getMainLooper())
    private val queryGeneration=VoiceRequestPolicy()
    private val speechGeneration=VoiceRequestPolicy()
    private val recordingGeneration=VoiceRequestPolicy()
    private val turnLock=Any()
    private val beginLock=Any()
    @Volatile private var activeTag:String?=null
    @Volatile private var pendingId:String?=null
    @Volatile private var queryCall:GnaniCall?=null
    @Volatile private var speechCall:GnaniCall?=null
    @Volatile private var sttCall:GnaniCall?=null
    @Volatile private var activationCall:GnaniCall?=null
    @Volatile private var closed=false
    private var recordingToken=0L
    private val playback=GnaniPlayback(context,event)
    private val recorder=GnaniRecorder(context,event) { wav,seconds,token ->
        if(closed || !recordingGeneration.current(token))wav.fill(0)
        else scope.launch { transcribe(wav,seconds,token) }.invokeOnCompletion { wav.fill(0) }
    }
    fun status()=secrets.status().put("provider","gnani").put("llm_model","evon-v3.5").put("tts_model","timbre-v2.5").put("stt_model","prisma-v3.0")
    fun configured()=!closed && secrets.configured()
    fun speechAvailable()=!closed && secrets.speechAvailable()
    suspend fun activateManaged(sttConsent:Boolean):JSONObject=withContext(Dispatchers.IO) {
        checkOpen();check(secrets.managed){"This build uses personal-key settings."}
        val revision=secrets.revision();val call=GnaniCall()
        synchronized(beginLock) { check(activationCall==null){"A coach activation is already in progress."};activationCall=call }
        try {
            val transport=ManagedCoachTransport(BuildConfig.COACH_PROXY_URL)
            fun json(response:GnaniHttpResponse):JSONObject {
                try {
                    if(response.status !in 200..299)throw GnaniFailure(ManagedCoachPolicy.failure(response.status))
                    check(response.contentType.substringBefore(';').trim().equals("application/json",true)){"The coach service returned an invalid activation response."}
                    return JSONObject(String(response.bytes,Charsets.UTF_8))
                } finally { response.bytes.fill(0) }
            }
            val health=json(transport.health(call))
            if(!health.optBoolean("configured",false) || health.optString("blocked").isNotBlank())
                throw GnaniFailure("The free coach service is currently unavailable. Offline coaching remains available.")
            call.checkActive()
            val install=json(transport.install(call))
            val expiry=ManagedCoachPolicy.activationExpiry(install.getString("expires_at"))
            synchronized(beginLock) {
                call.checkActive();checkOpen();check(activationCall===call){"Coach activation was cancelled."}
                secrets.activate(install.getString("device_token"),expiry,sttConsent,revision)
            }
            // Provisioning is not evidence of successful AI, speech or transcription.
            status()
        } catch(e:Exception) {
            if(e is CancellationException || e is GnaniFailure)throw e
            // Malformed enrollment JSON must never echo an opaque credential into WebView.
            throw GnaniFailure("The free coach service could not activate. No coach question or recording was sent. Try again explicitly or use offline coaching.")
        } finally { synchronized(beginLock) { if(activationCall===call)activationCall=null } }
    }
    private fun checkOpen() { check(!closed){"This coach session has closed."} }
    private fun coachEvent(status:String,tag:String,id:String="",text:String?=null) {
        event(JSONObject().put("source","coach").put("status",status).put("client_turn_id",tag).put("request_id",id).also { if(text!=null)it.put("text",text) })
    }
    private fun checkTurn(token:Long) { if(!queryGeneration.current(token) || closed)throw CancellationException("Coach turn cancelled.") }
    private fun envelope(body:JSONObject)=JSONObject().put("status",200).put("body",body)
    private fun cancelEngine(id:String?) {
        if(id==null)return
        runCatching { executor.execute { runCatching { LocalWorkspace(context).device("/device/coach-cancel",JSONObject().put("request_id",id)) } } }
    }
    fun cancel(clientTurnId:String?=null) {
        if(clientTurnId==null)synchronized(beginLock){activationCall?.cancel();activationCall=null}
        val id=synchronized(turnLock) {
            if(clientTurnId!=null && clientTurnId!=activeTag)return
            queryGeneration.next();queryCall?.cancel();queryCall=null;activeTag=null
            pendingId.also { pendingId=null }
        }
        cancelEngine(id)
    }
    suspend fun query(text:String,sessionId:String?,clientTurnId:String=""):JSONObject=withContext(Dispatchers.IO) {
        checkOpen();require(text.isNotBlank() && text.length<=1000){"Write a coach question of up to 1,000 characters."}
        require(clientTurnId.isBlank() || clientTurnId.matches(Regex("[A-Za-z0-9_-]{1,80}"))){"Invalid coach turn identifier."}
        this@GnaniAssistant.cancel()
        val tag=clientTurnId.ifBlank { UUID.randomUUID().toString() }
        val token=synchronized(turnLock) { activeTag=tag;queryGeneration.next() }
        var id=""
        coachEvent("thinking",tag)
        try {
            val workspace=LocalWorkspace(context)
            val input=JSONObject().put("text",text).also { if(!sessionId.isNullOrBlank())it.put("session_id",sessionId) }
            val knownOffline=http.liveNetwork && NativeReadiness.definitelyOffline(context)
            if(!configured() || knownOffline) {
                val result=workspace.request("/v8/coach","POST",input)
                checkTurn(token)
                result.optJSONObject("body")?.put("coach_mode","offline")?.put("coach_notice",if(knownOffline)"No network connection. Your guided coach and local plan remain available. No cloud request was made." else if(secrets.managed)"Offline guided coach. Activate the free private coach for contextual AI; service limits apply." else "Offline guided coach. Configure Gnani with available free credits for conversational AI.")
                coachEvent("done",tag)
                return@withContext result
            }
            val begun=synchronized(beginLock) { checkTurn(token);workspace.device("/device/coach-begin",input) }
            id=begun.getString("request_id")
            synchronized(turnLock) { if(queryGeneration.current(token))pendingId=id }
            checkTurn(token)
            val revision=secrets.revision()
            val messages=begun.getJSONArray("messages")
            val request=JSONObject().put("model","evon-v3.5").put("messages",messages).put("temperature",0.5)
                .put("max_tokens",GnaniPolicy.OUTPUT_TOKENS).put("reasoning_effort","none").put("stream",false)
                .put("response_format",JSONObject().put("type","json_object"))
            val bytes=request.toString().toByteArray(Charsets.UTF_8)
            var queryStage="request"
            val completed=try {
                require(messages.toString().length<=GnaniPolicy.INPUT_CHARS){"The coach context exceeds this phone's request limit."}
                secrets.reserve(inputChars=messages.toString().length,outputTokens=GnaniPolicy.OUTPUT_TOKENS)
                val call=GnaniCall();queryCall=call
                checkTurn(token)
                val response=post(GnaniPolicy.CHAT_PATH,"application/json",bytes,65536,call)
                queryStage="decode"
                checkTurn(token)
                check(secrets.revision()==revision && configured()){"Gnani settings changed while this reply was being prepared."}
                val responseBody=JSONObject(String(response.bytes,Charsets.UTF_8))
                // Never read, surface or persist provider reasoning fields.
                val content=responseBody.getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content")
                require(content.length in 2..10000){"Gnani returned an oversized or empty reply."}
                val answer=JSONObject(content)
                val reply=answer.getString("reply").trim()
                require(reply.length in 1..GnaniPolicy.REPLY_CHARS){"Gnani's reply exceeded the coach limit."}
                val commit=JSONObject().put("request_id",id).put("reply",reply)
                answer.optJSONObject("proposal")?.let { commit.put("proposal",it) }
                checkTurn(token)
                coachEvent("delta",tag,id,reply)
                queryStage="commit"
                val saved=workspace.device("/device/coach-complete",commit)
                if(http.liveNetwork)secrets.verified()
                saved
            } catch(e:Exception) {
                if(e is CancellationException)throw e
                checkTurn(token)
                val saved=workspace.device("/device/coach-complete",JSONObject().put("request_id",id).put("fallback",true))
                saved.put("coach_mode","offline").put("coach_notice","Gnani could not complete this turn. The offline guided coach answered instead. "+safeNotice(e))
                event(JSONObject().put("source","coach").put("status","error").put("client_turn_id",tag).put("request_id",id)
                    .put("text","Gnani was unavailable; using the offline guided reply.").put("failure_stage",queryStage)
                    .put("http_status",(e as? GnaniFailure)?.httpStatus ?: 0).put("service_error",(e as? GnaniFailure)?.serviceError ?: "none"))
                saved
            } finally { bytes.fill(0) }
            checkTurn(token)
            coachEvent("done",tag,id)
            envelope(completed)
        } catch(e:Exception) {
            if(e is CancellationException) { cancelEngine(id.takeIf { it.isNotBlank() });throw e }
            if(queryGeneration.current(token))coachEvent("error",tag,id,"The coach could not complete this turn. Your activity records have not changed.")
            throw e
        } finally {
            synchronized(turnLock) { if(queryGeneration.current(token)){pendingId=null;queryCall=null;activeTag=null} }
        }
    }
    private fun safeNotice(error:Exception)=when {
        error is GnaniFailure->error.message.orEmpty()
        error is IllegalStateException && error.message?.contains("cap") == true->"Today's local cap may be reached. Check native Gnani settings."
        else->if(secrets.managed)"Check your connection and private coach settings before trying again. No automatic retry was made." else "Check your connection and the Gnani account before trying again. No automatic retry was made."
    }
    private class GnaniFailure(message:String,val httpStatus:Int=0,val serviceError:String="none"):Exception(message)
    private suspend fun post(path:String,type:String,bytes:ByteArray,maximum:Int,call:GnaniCall):GnaniHttpResponse {
        val key=secrets.credential()
        return suspendCancellableCoroutine { continuation ->
            continuation.invokeOnCancellation { call.cancel() }
            executor.execute {
                try {
                    val response=http.post(path,key,type,bytes,maximum,call)
                    if(response.status !in 200..299) {
                        // Only relay-defined fixed enums may enter diagnostics; never echo bodies.
                        val serviceError=if(secrets.managed)runCatching { JSONObject(String(response.bytes,Charsets.UTF_8)).optString("error") }
                            .getOrDefault("").takeIf { it in setOf("invalid_request","invalid_wav","unauthorized","daily_limit","proxy_busy","upstream_refused","upstream_failed","upstream_timeout","invalid_upstream_reply","request_failed","not_configured","provider_blocked","service_unavailable") } ?: "none" else "none"
                        response.bytes.fill(0)
                        if(GnaniPolicy.blocks(response.status) || (secrets.managed && response.status==503))secrets.block(response.status)
                        throw GnaniFailure(if(secrets.managed)ManagedCoachPolicy.failure(response.status) else when(response.status){401,403->"Gnani rejected the credential. Reconnect explicitly in native settings.";402->"Gnani reported a credit or payment limit. Gnani has been disabled.";429->"Gnani reported a quota limit. Gnani has been disabled until an explicit reconnect.";in 300..399->"Gnani redirected the request. The redirect was refused.";else->"Gnani could not finish the request. No automatic retry was made."},response.status,serviceError)
                    }
                    if(continuation.isActive)continuation.resume(response) else response.bytes.fill(0)
                } catch(e:Exception) { if(continuation.isActive)continuation.resumeWithException(e) }
            }
        }
    }
    fun speak(text:String,gender:String,style:String,allowPlayback:()->Boolean={true},answer:(JSONObject?,String?)->Unit) {
        checkOpen();require(text.isNotBlank() && text.length<=GnaniPolicy.SPEECH_CHARS){"Choose a reply of at most 1,800 characters."}
        val spoken=SpokenValues.normalize(text)
        require(spoken.length<=GnaniPolicy.SPEECH_CHARS){"This reply is too long after expanding spoken numbers. Choose a shorter reply."}
        val voice=GnaniPolicy.voice(gender,style)
        stopSpeaking();val token=speechGeneration.next();val revision=secrets.revision()
        event(JSONObject().put("source","tts").put("provider","gnani").put("status","preparing"))
        scope.launch {
            var speechStage="request"
            var audioFailure="none"
            try {
                check(configured()){if(secrets.managed)"Activate the free private coach first." else "Enable Gnani with verified free credits in native settings first."}
                secrets.reserve(speechChars=spoken.length)
                val request=JSONObject().put("model","timbre-v2.5").put("voice",voice).put("language","en-IN").put("text",spoken)
                    .put("audio_config",JSONObject().put("sample_rate",24000).put("container","wav"))
                val call=GnaniCall();speechCall=call
                if(!speechGeneration.current(token))throw CancellationException()
                val response=post(GnaniPolicy.TTS_PATH,"application/json",request.toString().toByteArray(Charsets.UTF_8),8_000_000,call)
                speechStage="audio_decode"
                val pcm=try { GnaniAudio.wav(response.bytes) } catch(e:IllegalArgumentException) {
                    audioFailure=when(e.message) {
                        "Gnani did not return a supported WAV recording."->"not_wav"
                        "The Gnani audio file is incomplete."->"incomplete_wav"
                        "The Gnani audio encoding is unsupported."->"encoding"
                        "The Gnani audio format is unsupported."->"format"
                        "The Gnani audio exceeds this phone's playback limit."->"duration_or_data"
                        else->"unsupported"
                    };throw e
                } finally { response.bytes.fill(0) }
                var handedOff=false
                try {
                    withContext(Dispatchers.Main) {
                        if(closed || !speechGeneration.current(token) || secrets.revision()!=revision || !configured())throw CancellationException()
                        speechStage="playback"
                        playback.play(pcm,allowPlayback);handedOff=true
                        if(http.liveNetwork)secrets.verified()
                        answer(JSONObject().put("provider","gnani").put("voice_id",voice).put("voice_style",style).put("voice_gender",gender).put("offline",false),null)
                    }
                } finally { if(!handedOff)pcm.wipe() }
            } catch(e:Exception) {
                if(e !is CancellationException && speechGeneration.current(token) && !closed)withContext(Dispatchers.Main) {
                    event(JSONObject().put("source","tts").put("provider","gnani").put("status","error").put("error",safeNotice(e))
                        .put("error_stage",speechStage).put("audio_failure",audioFailure).put("failure_type",when(e){is IllegalArgumentException->"invalid_audio_or_input";is IllegalStateException->"unavailable_state";is java.io.IOException->"transport";is GnaniFailure->"provider_refused";else->"unavailable"}))
                    answer(null,safeNotice(e))
                }
            } finally { if(speechGeneration.current(token))speechCall=null }
        }
    }
    fun stopSpeaking() {
        speechGeneration.next();speechCall?.cancel();speechCall=null
        if(Looper.myLooper()==Looper.getMainLooper())playback.stop() else main.post { playback.stop() }
    }
    fun startListening() {
        checkOpen();check(speechAvailable()){"Enable cloud transcription and confirm its privacy choice in native Gnani settings."}
        stopListening(false);stopSpeaking();recordingToken=recordingGeneration.next();recorder.start(recordingToken)
    }
    fun stopListening(submit:Boolean=true) {
        if(!submit){recordingGeneration.next();sttCall?.cancel();sttCall=null}
        recorder.stop(submit)
    }
    private suspend fun transcribe(wav:ByteArray,seconds:Int,token:Long) {
        var multipart:ByteArray?=null
        try {
            if(closed || !recordingGeneration.current(token))throw CancellationException()
            check(speechAvailable()){"Cloud transcription is disabled."}
            val revision=secrets.revision();secrets.reserve(sttSeconds=seconds)
            event(JSONObject().put("status","processing").put("provider","gnani").put("source","stt"))
            val boundary="gritfit-"+UUID.randomUUID().toString()
            val output=ByteArrayOutputStream()
            fun part(name:String,value:String){output.write(("--$boundary\r\nContent-Disposition: form-data; name=\"$name\"\r\n\r\n$value\r\n").toByteArray(Charsets.UTF_8))}
            part("model","prisma-v3.0");part("language_code","en-IN")
            output.write(("--$boundary\r\nContent-Disposition: form-data; name=\"audio_file\"; filename=\"question.wav\"\r\nContent-Type: audio/wav\r\n\r\n").toByteArray(Charsets.UTF_8))
            output.write(wav);output.write(("\r\n--$boundary--\r\n").toByteArray(Charsets.US_ASCII));multipart=output.toByteArray()
            val call=GnaniCall();sttCall=call
            if(!recordingGeneration.current(token))throw CancellationException()
            val response=post(GnaniPolicy.STT_PATH,"multipart/form-data; boundary=$boundary",multipart,32768,call)
            if(closed || !recordingGeneration.current(token) || secrets.revision()!=revision)throw CancellationException()
            val body=JSONObject(String(response.bytes,Charsets.UTF_8));check(body.optBoolean("success",true)){"Gnani could not transcribe that recording."}
            val text=body.optString("transcript").trim().take(1000)
            if(http.liveNetwork)secrets.verified()
            event(JSONObject().put("status",if(text.isBlank())"stopped" else "result").put("text",text).put("provider","gnani").put("source","stt").put("review_required",true))
        } catch(e:Exception) {
            if(e !is CancellationException && !closed && recordingGeneration.current(token))event(JSONObject().put("status","error").put("provider","gnani").put("error",safeNotice(e)))
        } finally { wav.fill(0);multipart?.fill(0);if(recordingGeneration.current(token))sttCall=null }
    }
    fun forget() { cancel();stopListening(false);stopSpeaking();secrets.forget() }
    fun close() { cancel();stopListening(false);stopSpeaking();closed=true;recorder.close();scope.cancel();executor.shutdown() }
}
