package `in`.gritfit.companion

import java.net.URI
import java.util.Locale

/** One explicit server origin; pairing credentials never follow redirects or cross origins. */
object ServerPolicy {
    fun exportFilename(value: String): Boolean = value.matches(Regex("[A-Za-z0-9_.-]{1,100}[.]json"))

    fun normalize(value: String, debug: Boolean): String {
        val uri = try { URI(value.trim()) } catch (_: Exception) { throw IllegalArgumentException("Enter a valid server address.") }
        val scheme = uri.scheme?.lowercase(Locale.ROOT)
        val host = uri.host?.lowercase(Locale.ROOT)
        require(!host.isNullOrBlank() && uri.rawUserInfo == null && uri.rawQuery == null && uri.rawFragment == null &&
            (uri.rawPath.isNullOrEmpty() || uri.rawPath == "/") && uri.port in -1..65535 && uri.port != 0) {
            "Use the server's address without a path, password, query or fragment."
        }
        require(scheme == "https" || (debug && scheme == "http" && localHost(host))) {
            "Use HTTPS. A debug build also accepts a local Wi-Fi or emulator HTTP address."
        }
        val port = if (uri.port == -1 || (scheme == "https" && uri.port == 443) || (scheme == "http" && uri.port == 80)) "" else ":${uri.port}"
        val address = if (host.contains(':') && !host.startsWith('[')) "[$host]" else host
        return "$scheme://$address$port"
    }

    private fun localHost(host: String): Boolean {
        if (host in setOf("localhost", "127.0.0.1", "10.0.2.2", "[::1]", "::1")) return true
        val parts = host.split('.')
        if (parts.size != 4 || parts.any { it.toIntOrNull() !in 0..255 || (it.length > 1 && it.startsWith('0')) }) return false
        val n = parts.map { it.toInt() }
        return n[0] == 10 || (n[0] == 192 && n[1] == 168) || (n[0] == 172 && n[1] in 16..31)
    }

    fun sameOrigin(server: String, candidate: String): Boolean = try {
        val base = URI(server); val uri = URI(candidate)
        fun port(u: URI) = if (u.port >= 0) u.port else if (u.scheme.equals("https", true)) 443 else 80
        uri.rawUserInfo == null && base.scheme.equals(uri.scheme, true) && base.host.equals(uri.host, true) && port(base) == port(uri)
    } catch (_: Exception) { false }

    fun externalLink(value: String): Boolean = try {
        val uri = URI(value)
        uri.scheme.equals("https", true) && !uri.host.isNullOrBlank() && uri.rawUserInfo == null
    } catch (_: Exception) { false }
}
