package `in`.gritfit.companion

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URI
import android.content.Context

class GritfitApi(private val secrets: DeviceSecrets, private val context: Context) {
    fun request(path: String, payload: JSONObject? = null): JSONObject {
        require(path.startsWith("/api/device/") && !path.contains("..") && !path.startsWith("//")) { "Invalid device endpoint." }
        if (WorkspaceMode.local(context)) return LocalWorkspace(context).device(path.removePrefix("/api"),payload)
        val (server, token) = secrets.credentials()
        require(token.isNotEmpty()) { "Connect this phone to Gritfit before syncing." }
        val base = URI(ServerPolicy.normalize(server, BuildConfig.DEBUG))
        val connection = base.resolve(path).toURL().openConnection() as HttpURLConnection
        return try {
            connection.connectTimeout = 10000; connection.readTimeout = 15000
            connection.instanceFollowRedirects = false
            connection.setRequestProperty("Authorization", "Bearer $token")
            if (payload != null) {
                connection.requestMethod = "POST"; connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(payload.toString().toByteArray()) }
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val text = stream?.bufferedReader()?.use { reader ->
                val buffer = CharArray(4096); val result = StringBuilder()
                while (true) {
                    val count = reader.read(buffer)
                    if (count < 0) break
                    check(result.length + count <= 1_048_576) { "The server response is too large." }
                    result.append(buffer, 0, count)
                }
                result.toString()
            } ?: "{}"
            val result = JSONObject(text)
            check(code in 200..299) { result.optString("detail", "Server request failed ($code)") }
            result
        } finally { connection.disconnect() }
    }
}
