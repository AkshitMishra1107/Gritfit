package `in`.gritfit.companion

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import org.json.JSONObject
import java.security.KeyStore
import java.time.LocalDate
import java.time.ZoneOffset
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Native-only key and consent. Never part of LocalWorkspace or its export. */
class GnaniSecrets(context:Context,private val managedOrigin:String=BuildConfig.COACH_PROXY_URL) {
    companion object { private val lock=Any();private const val ALIAS="gritfit_gnani" }
    private val prefs=context.applicationContext.getSharedPreferences("gritfit_gnani_private",Context.MODE_PRIVATE)
    val managed get()=managedOrigin.isNotBlank()
    private fun encryptionKey(create:Boolean):SecretKey {
        val store=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(ALIAS,null) as? SecretKey)?.let { return it }
        check(create){"The saved Gnani credential cannot be opened. Enter it again."}
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setKeySize(256).setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());generateKey()
        }
    }
    private fun decrypt(name:String,iv:String):String {
        val encrypted=prefs.getString(name,null) ?: return ""
        return runCatching {
            val cipher=Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE,encryptionKey(false),GCMParameterSpec(128,Base64.decode(prefs.getString(iv,""),Base64.NO_WRAP)))
            String(cipher.doFinal(Base64.decode(encrypted,Base64.NO_WRAP)),Charsets.UTF_8)
        }.getOrDefault("")
    }
    internal fun apiKey():String=synchronized(lock) { decrypt("credential","iv") }
    internal fun credential():String=synchronized(lock) { if(managed)deviceToken() else apiKey() }
    internal fun deviceToken():String=synchronized(lock) {
        if(!managed || prefs.getString("device_origin","")!=managedOrigin || prefs.getLong("device_expires",0)<=System.currentTimeMillis())return@synchronized ""
        decrypt("device_credential","device_iv").takeIf { ManagedCoachPolicy.validToken(it) }.orEmpty()
    }
    private fun modeMatches()=prefs.getString("credential_mode","personal_key")==if(managed)"managed" else "personal_key"
    private fun contextConsent()=modeMatches() && prefs.getBoolean("context_consent",false)
    fun enabled()=modeMatches() && prefs.getBoolean("enabled",false)
    fun configured()=enabled() && contextConsent() && prefs.getString("blocked","").isNullOrBlank() &&
        (if(managed)deviceToken().isNotBlank() else prefs.getBoolean("free_confirmed",false) && apiKey().isNotBlank())
    fun speechAvailable()=configured() && prefs.getBoolean("stt_consent",false)
    fun revision()=prefs.getLong("revision",0)
    fun save(key:String,enabled:Boolean,contextConsent:Boolean,freeConfirmed:Boolean,sttConsent:Boolean,dailyRequests:Int) = synchronized(lock) {
        check(!managed){"Use private coach activation on this build."}
        require(dailyRequests in 1..GnaniPolicy.MAX_DAILY_REQUESTS){"Choose between 1 and 120 requests per day."}
        val editor=prefs.edit()
        if(key.isNotBlank()) {
            require(key.length in 8..2000 && key.none { it.isISOControl() }){"Check the API key."}
            val cipher=Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE,encryptionKey(true)) }
            editor.putString("credential",Base64.encodeToString(cipher.doFinal(key.trim().toByteArray(Charsets.UTF_8)),Base64.NO_WRAP))
                .putString("iv",Base64.encodeToString(cipher.iv,Base64.NO_WRAP))
        }
        if(enabled)check(contextConsent && freeConfirmed && (key.isNotBlank() || apiKey().isNotBlank())){"Enter a key and confirm context sharing and available free credits first."}
        check(editor.putString("credential_mode","personal_key").putBoolean("enabled",enabled).putBoolean("context_consent",contextConsent).putBoolean("free_confirmed",freeConfirmed)
            .putBoolean("stt_consent",sttConsent).putInt("daily_requests",dailyRequests).remove("blocked").putBoolean("live_verified",false)
            .putLong("revision",revision()+1).commit()){"The Gnani settings could not be saved."}
    }
    /** Explicit activation only; never automatically renew a token after a provider request. */
    internal fun activate(token:String,expiresAt:Long,sttConsent:Boolean,expectedRevision:Long)=synchronized(lock) {
        check(managed && revision()==expectedRevision){"Coach settings changed during activation. Try again explicitly."}
        ManagedCoachPolicy.origin(managedOrigin)
        require(ManagedCoachPolicy.validToken(token) && expiresAt>System.currentTimeMillis() && expiresAt<=System.currentTimeMillis()+8L*24*60*60*1000){"The coach service returned an invalid activation."}
        val cipher=Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE,encryptionKey(true)) }
        check(prefs.edit().putString("device_credential",Base64.encodeToString(cipher.doFinal(token.toByteArray(Charsets.UTF_8)),Base64.NO_WRAP))
            .putString("device_iv",Base64.encodeToString(cipher.iv,Base64.NO_WRAP)).putString("device_origin",managedOrigin).putLong("device_expires",expiresAt)
            .putString("credential_mode","managed").putBoolean("enabled",true).putBoolean("context_consent",true).putBoolean("stt_consent",sttConsent).remove("free_confirmed")
            .remove("blocked").putBoolean("live_verified",false).putLong("revision",revision()+1).commit()){"Coach activation could not be saved."}
    }
    fun saveManaged(enabled:Boolean,contextConsent:Boolean,sttConsent:Boolean,dailyRequests:Int)=synchronized(lock) {
        check(managed)
        require(dailyRequests in 1..ManagedCoachPolicy.DAILY_REQUESTS){"Choose between 1 and 10 requests per day."}
        val effectiveEnabled=enabled && contextConsent
        if(effectiveEnabled)check(deviceToken().isNotBlank() && prefs.getString("blocked","").isNullOrBlank()){"Activate or explicitly reconnect the private coach first."}
        check(prefs.edit().putString("credential_mode","managed").putBoolean("enabled",effectiveEnabled).putBoolean("context_consent",contextConsent).putBoolean("stt_consent",sttConsent)
            .putInt("daily_requests",dailyRequests).putLong("revision",revision()+1).commit()){"Coach settings could not be saved."}
    }
    private fun dailyRequests()=prefs.getInt("daily_requests",if(managed)ManagedCoachPolicy.DAILY_REQUESTS else GnaniPolicy.DEFAULT_DAILY_REQUESTS).coerceIn(1,if(managed)ManagedCoachPolicy.DAILY_REQUESTS else GnaniPolicy.MAX_DAILY_REQUESTS)
    private fun rollDay() {
        val today=LocalDate.now(ZoneOffset.UTC).toString()
        if(GnaniPolicy.dayMayReset(prefs.getString("day","").orEmpty(),today)) {
            check(prefs.edit().putString("day",today).putInt("requests",0).putInt("input_chars",0).putInt("output_tokens_reserved",0).putInt("speech_chars",0).putInt("stt_seconds",0).commit())
        }
    }
    internal fun reserve(inputChars:Int=0,outputTokens:Int=0,speechChars:Int=0,sttSeconds:Int=0)=synchronized(lock) {
        check(configured()){"Gnani is off or needs an explicit reconnect in its native settings."}
        rollDay()
        check(GnaniPolicy.fits(prefs.getInt("requests",0),1,dailyRequests()) &&
            GnaniPolicy.fits(prefs.getInt("input_chars",0),inputChars,GnaniPolicy.DAILY_INPUT_CHARS) &&
            GnaniPolicy.fits(prefs.getInt("output_tokens_reserved",0),outputTokens,GnaniPolicy.DAILY_OUTPUT_TOKENS) &&
            GnaniPolicy.fits(prefs.getInt("speech_chars",0),speechChars,GnaniPolicy.DAILY_SPEECH_CHARS) &&
            GnaniPolicy.fits(prefs.getInt("stt_seconds",0),sttSeconds,GnaniPolicy.DAILY_STT_SECONDS)){"Today's local Gnani cap is reached. Offline text remains available. These counters do not measure your account balance."}
        check(prefs.edit().putInt("requests",prefs.getInt("requests",0)+1).putInt("input_chars",prefs.getInt("input_chars",0)+inputChars)
            .putInt("output_tokens_reserved",prefs.getInt("output_tokens_reserved",0)+outputTokens).putInt("speech_chars",prefs.getInt("speech_chars",0)+speechChars)
            .putInt("stt_seconds",prefs.getInt("stt_seconds",0)+sttSeconds).commit()){"Could not reserve the local usage allowance."}
    }
    internal fun verified() { prefs.edit().putBoolean("live_verified",true).apply() }
    internal fun block(code:Int)=synchronized(lock) {
        val editor=prefs.edit().putString("blocked",when(code){401,403->"authentication";402->"payment_or_credits";503->"service_unavailable";else->"quota"})
            .putBoolean("enabled",false).putBoolean("live_verified",false).putLong("revision",revision()+1)
        if(managed && ManagedCoachPolicy.authFailed(code))editor.remove("device_credential").remove("device_iv").remove("device_expires").remove("device_origin")
        editor.commit()
    }
    fun forget()=synchronized(lock) { prefs.edit().remove("credential").remove("iv").remove("device_credential").remove("device_iv").remove("device_expires").remove("device_origin").remove("context_consent").remove("free_confirmed").remove("stt_consent").remove("blocked").putBoolean("enabled",false).putBoolean("live_verified",false).putLong("revision",revision()+1).commit() }
    fun status():JSONObject=synchronized(lock) {
        rollDay()
        JSONObject().put("configured",configured()).put("enabled",enabled()).put("managed_available",managed).put("transport",if(managed)"managed" else "personal_key")
            .put("key_present",!managed && apiKey().isNotBlank()).put("activation_required",managed && !configured()).put("live_verified",prefs.getBoolean("live_verified",false))
            .put("readiness",if(configured())if(prefs.getBoolean("live_verified",false))"connected" else "ready_unverified" else "needs_setup")
            .put("blocked",prefs.getString("blocked","")).put("blocked_reason",prefs.getString("blocked","")).put("cloud_stt_enabled",speechAvailable())
            .put("context_consent",contextConsent()).put("free_allocation_confirmed",!managed && modeMatches() && prefs.getBoolean("free_confirmed",false))
            .put("balance_authoritative",false).put("usage_notice",if(managed)"Local reservations include failed requests. The service also enforces shared free limits. These counters are not a provider credit balance." else "Local reservations, including failed requests. Check Gnani for your actual remaining free credits; this is not a credit balance.")
            .put("usage",JSONObject().put("day",prefs.getString("day","")).put("requests",prefs.getInt("requests",0)).put("input_chars",prefs.getInt("input_chars",0))
                .put("output_tokens_reserved",prefs.getInt("output_tokens_reserved",0)).put("speech_chars",prefs.getInt("speech_chars",0)).put("stt_seconds",prefs.getInt("stt_seconds",0)))
            .put("caps",JSONObject().put("daily_requests",dailyRequests()).put("daily_input_chars",GnaniPolicy.DAILY_INPUT_CHARS).put("daily_output_tokens",GnaniPolicy.DAILY_OUTPUT_TOKENS)
                .put("daily_speech_chars",GnaniPolicy.DAILY_SPEECH_CHARS).put("daily_stt_seconds",GnaniPolicy.DAILY_STT_SECONDS).put("request_input_chars",GnaniPolicy.INPUT_CHARS)
                .put("request_output_tokens",GnaniPolicy.OUTPUT_TOKENS).put("request_speech_chars",GnaniPolicy.SPEECH_CHARS).put("record_seconds",GnaniPolicy.RECORD_SECONDS))
    }
}
