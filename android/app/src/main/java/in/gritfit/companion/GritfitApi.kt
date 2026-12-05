package `in`.gritfit.companion

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URI

class GritfitApi(private val secrets: DeviceSecrets) {
    fun request(path: String, payload: JSONObject? = null): JSONObject {
        val base = URI(secrets.baseUrl())
        require(base.scheme == "https" || (BuildConfig.DEBUG && base.scheme == "http" && base.host in setOf("10.0.2.2", "127.0.0.1", "localhost"))) { "Use HTTPS, or a debug localhost/emulator URL." }
        require(!base.host.isNullOrBlank() && base.userInfo == null && base.query == null && base.fragment == null) { "Invalid server address." }
        val connection = base.resolve(path).toURL().openConnection() as HttpURLConnection
        return try {
            connection.connectTimeout = 10000; connection.readTimeout = 15000
            connection.instanceFollowRedirects = false
            connection.setRequestProperty("Authorization", "Bearer ${secrets.token()}")
            if (payload != null) {
                connection.requestMethod = "POST"; connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(payload.toString().toByteArray()) }
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val text = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
            val result = JSONObject(text)
            check(code in 200..299) { result.optString("detail", "Server request failed ($code)") }
            result
        } finally { connection.disconnect() }
    }
}
