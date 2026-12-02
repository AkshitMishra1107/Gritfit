package `in`.gritfit.companion

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class DeviceSecrets(context: Context) {
    private val preferences = context.getSharedPreferences("gritfit", Context.MODE_PRIVATE)
    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey("gritfit_device", null) as? SecretKey)?.let { return it }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder("gritfit_device", KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
            generateKey()
        }
    }
    fun save(baseUrl: String, token: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key()) }
        preferences.edit().putString("base_url", baseUrl.trimEnd('/'))
            .putString("token", Base64.encodeToString(cipher.doFinal(token.toByteArray()), Base64.NO_WRAP))
            .putString("iv", Base64.encodeToString(cipher.iv, Base64.NO_WRAP)).apply()
    }
    fun token(): String {
        val token = preferences.getString("token", null) ?: return ""
        return try {
            Cipher.getInstance("AES/GCM/NoPadding").run {
                init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, Base64.decode(preferences.getString("iv", ""), Base64.NO_WRAP)))
                String(doFinal(Base64.decode(token, Base64.NO_WRAP)))
            }
        } catch (_: Exception) { "" }
    }
    fun baseUrl() = preferences.getString("base_url", "") ?: ""
    fun observedSince() = preferences.getLong("observed_since", 0)
    fun startObserving() { if (observedSince() == 0L) preferences.edit().putLong("observed_since", System.currentTimeMillis()).apply() }
    fun stopObserving() { preferences.edit().remove("observed_since").apply() }
    fun clear() { preferences.edit().clear().apply() }
}
