package `in`.gritfit.companion

object LocalRequestPolicy {
    fun allowed(path: String, method: String, native: Boolean): Boolean =
        path.matches(Regex("/[A-Za-z0-9_/-]{0,160}")) && !path.contains("//") &&
            method in setOf("GET","POST","DELETE") && (native || !path.startsWith("/device/"))
}
