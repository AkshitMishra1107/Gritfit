package `in`.gritfit.companion

/** The system picker grants one audio URI, never arbitrary paths/private app data. */
object AudioUploadPolicy {
    const val MAX_BYTES = 2_000_000L

    fun accepts(scheme: String?, mime: String?, size: Long?, providerUid: Int?, appUid: Int): Boolean {
        if (scheme != "content" || providerUid == null || providerUid == appUid) return false
        val type = mime?.substringBefore(';')?.lowercase().orEmpty()
        if (!type.startsWith("audio/") && type != "application/ogg") return false
        return size == null || size in 100..MAX_BYTES
    }
    fun acceptsBackup(scheme: String?, mime: String?, name: String?, size: Long?, providerUid: Int?, appUid: Int): Boolean {
        if (scheme != "content" || providerUid == null || providerUid == appUid) return false
        if (name?.endsWith(".json",true) != true) return false
        if (mime?.substringBefore(';')?.lowercase() !in setOf("application/json","text/json","text/plain","application/octet-stream")) return false
        return size == null || size in 2..8_388_608L
    }
}
