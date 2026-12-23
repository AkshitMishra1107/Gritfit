package `in`.gritfit.companion

import android.content.Context

object WorkspaceMode {
    const val ORIGIN = "https://appassets.androidplatform.net"
    const val START = "$ORIGIN/assets/index.html"
    fun local(context: Context) = context.getSharedPreferences("gritfit_shell",Context.MODE_PRIVATE)
        .getString("mode","local") != "server"
    fun select(context: Context, local: Boolean) = context.getSharedPreferences("gritfit_shell",Context.MODE_PRIVATE)
        .edit().putString("mode",if (local) "local" else "server").apply()
}
