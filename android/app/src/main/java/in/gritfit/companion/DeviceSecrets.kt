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
    companion object { private val pairingLock = Any() }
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
    fun save(baseUrl: String, token: String) = synchronized(pairingLock) {
        val pairingChanged = baseUrl.trimEnd('/') != this.baseUrl() || token != this.token()
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key()) }
        preferences.edit().putString("base_url", baseUrl.trimEnd('/'))
            .putString("token", Base64.encodeToString(cipher.doFinal(token.toByteArray()), Base64.NO_WRAP))
            .putString("iv", Base64.encodeToString(cipher.iv, Base64.NO_WRAP))
            .also { if (pairingChanged) it.remove("usage_synced").remove("workouts_synced").remove("observed_since") }.apply()
    }
    fun token(): String = synchronized(pairingLock) {
        val token = preferences.getString("token", null) ?: return@synchronized ""
        try {
            Cipher.getInstance("AES/GCM/NoPadding").run {
                init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, Base64.decode(preferences.getString("iv", ""), Base64.NO_WRAP)))
                String(doFinal(Base64.decode(token, Base64.NO_WRAP)))
            }
        } catch (_: Exception) { "" }
    }
    fun baseUrl(): String = synchronized(pairingLock) { preferences.getString("base_url", "") ?: "" }
    /** A request keeps one server/token pair even if the owner changes servers mid-sync. */
    fun credentials(): Pair<String, String> = synchronized(pairingLock) { baseUrl() to token() }
    fun observedSince() = preferences.getLong("observed_since", 0)
    fun startObserving() { if (observedSince() == 0L) preferences.edit().putLong("observed_since", System.currentTimeMillis()).apply() }
    fun stopObserving() { preferences.edit().remove("observed_since").apply() }
    fun usageSynced(id: String) = id in preferences.getStringSet("usage_synced", emptySet()).orEmpty()
    fun workoutSynced(id: String) = id in preferences.getStringSet("workouts_synced", emptySet()).orEmpty()
    fun markUsageSynced(id: String) = remember("usage_synced", id)
    fun markWorkoutSynced(id: String) = remember("workouts_synced", id)
    private fun remember(key: String, id: String) {
        val ids = preferences.getStringSet(key, emptySet()).orEmpty().toMutableSet()
        ids.add(id)
        preferences.edit().putStringSet(key, ids).apply()
    }
    fun clear() = synchronized(pairingLock) { preferences.edit().clear().apply() }
}
