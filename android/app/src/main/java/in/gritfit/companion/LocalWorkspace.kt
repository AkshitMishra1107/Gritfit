package `in`.gritfit.companion

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.AtomicFile
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject
import java.io.File
import java.security.KeyStore
import java.time.Instant
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** One encrypted phone workspace, with the same recovery rules as the desktop app. */
class LocalWorkspace(context: Context, private val now: () -> Instant = { Instant.now() }, filename: String = "workspace.bin") {
    companion object { private val lock = Any(); private const val KEY = "gritfit_workspace" }
    private val context = context.applicationContext
    private val file = AtomicFile(File(this.context.filesDir,filename.also {
        require(it.matches(Regex("[A-Za-z0-9_-]+[.]bin"))) { "Invalid workspace filename." }
    }))

    private fun key(create: Boolean = true): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(KEY,null) as? SecretKey)?.let { return it }
        check(create) { "This workspace's private key is unavailable. Its saved data has been preserved." }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(KEY,KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setKeySize(256).setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
            generateKey()
        }
    }

    private fun read(): String {
        if (!file.baseFile.exists() && !File(file.baseFile.path + ".bak").exists()) return "{}"
        return try {
            val saved = file.readFully()
            check(saved.size > 30 && saved[0] == 1.toByte())
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE,key(false),GCMParameterSpec(128,saved.copyOfRange(1,13)))
            String(cipher.doFinal(saved.copyOfRange(13,saved.size)),Charsets.UTF_8)
        } catch (_: Exception) { throw IllegalStateException("Your saved workspace could not be opened. Its encrypted data has been preserved.") }
    }

    private fun write(workspace: JSONObject) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE,key()) }
        check(cipher.iv.size == 12)
        val encrypted = byteArrayOf(1) + cipher.iv + cipher.doFinal(workspace.toString().toByteArray(Charsets.UTF_8))
        val output = file.startWrite()
        try { output.write(encrypted); file.finishWrite(output) }
        catch (error: Exception) { file.failWrite(output); throw error }
    }

    fun request(path: String, method: String = "GET", body: JSONObject? = null, native: Boolean = false): JSONObject =
        request(JSONObject().put("path",path).put("method",method).also { if (body != null) it.put("body",body) },native)

    fun request(input: JSONObject, native: Boolean = false): JSONObject = synchronized(lock) {
        val path = input.optString("path")
        val method = input.optString("method","GET").uppercase()
        require(LocalRequestPolicy.allowed(path,method,native)) { "This phone action is unavailable." }
        // Never forward caller-controlled native privileges or a caller-controlled clock.
        val request = JSONObject().put("path",path).put("method",method).put("native",native)
        for (name in listOf("body","binary_base64","mime")) if (input.has(name)) request.put(name,input.get(name))
        check(request.toString().length <= 8_400_000) { "This phone request is too large." }
        if (!Python.isStarted()) Python.start(AndroidPlatform(context))
        val engine = Python.getInstance().getModule("backend.offline_api")
        val result = JSONObject(engine.callAttr("handle",read(),request.toString(),now().toString()).toString())
        if (result.optBoolean("persist",true)) {
            write(result.getJSONObject("workspace"))
            if(result.getInt("status") in 200..299 && ((path in setOf("/account","/account/reset","/v8/account") && method=="DELETE") || (path in setOf("/import","/v8/import") && method=="POST"))) {
                // A restored/reset profile must explicitly re-enable permissions
                // and recipient transport; old opt-ins never silently carry over.
                BackgroundWork.forget(context)
            }
        }
        JSONObject().put("status",result.getInt("status")).put("body",result.opt("body"))
    }

    fun device(path: String, body: JSONObject? = null): JSONObject {
        val result = request(path,if (body == null) "GET" else "POST",body,true)
        val value = result.optJSONObject("body") ?: JSONObject()
        check(result.getInt("status") in 200..299) { value.optString("detail","This phone action could not be completed.") }
        return value
    }
}
