package `in`.gritfit.companion

import android.Manifest
import android.app.AlertDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.text.InputType
import android.view.View
import android.webkit.*
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.health.connect.client.HealthConnectClient
import androidx.lifecycle.lifecycleScope
import androidx.webkit.JavaScriptReplyProxy
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

/** Complete Gritfit interface; native phone access is bound to one chosen server origin. */
class FullAppActivity : ComponentActivity() {
    private var web: WebView? = null
    private var server = ""
    private var nativeToolbar: View? = null
    private lateinit var progress: ProgressBar
    private lateinit var errorPanel: LinearLayout
    private lateinit var errorText: TextView
    private var mediaPermission: PermissionRequest? = null
    private var filePicker: ValueCallback<Array<Uri>>? = null
    private var notificationReply: Pair<String, JavaScriptReplyProxy>? = null
    private data class SaveRequest(val id: String, val reply: JavaScriptReplyProxy, val bytes: ByteArray)
    private var saveRequest: SaveRequest? = null

    private val microphone = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        mediaPermission?.let {
            if (granted && trustedPage() && ServerPolicy.sameOrigin(server, it.origin.toString()))
                it.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) else it.deny()
        }
        mediaPermission = null
    }
    private val notifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        getSharedPreferences("gritfit_worker", MODE_PRIVATE).edit().putBoolean("reminders_enabled", granted).apply()
        BackgroundWork.configure(this)
        if (granted) BackgroundWork.refreshReminders(this)
        notificationReply?.let { (id, reply) -> respond(reply, id, JSONObject().put("granted", granted)) }
        notificationReply = null
    }
    private val chooseFile = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val selection = if (result.resultCode == RESULT_OK) result.data?.data?.let { arrayOf(it) } else null
        filePicker?.onReceiveValue(selection); filePicker = null
    }
    private val saveFile = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val pending = saveRequest; saveRequest = null
        if (pending != null) {
            val uri = if (result.resultCode == RESULT_OK) result.data?.data else null
            if (uri == null) respond(pending.reply, pending.id, null, "Export cancelled.")
            else lifecycleScope.launch {
                try {
                    withContext(Dispatchers.IO) { checkNotNull(contentResolver.openOutputStream(uri)).use { it.write(pending.bytes) } }
                    respond(pending.reply, pending.id, JSONObject().put("saved", true))
                } catch (e: Exception) {
                    if (e is CancellationException) throw e
                    respond(pending.reply, pending.id, null, "Could not save the export. Choose a writable location.")
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (web?.canGoBack() == true) web?.goBack() else {
                    isEnabled = false; onBackPressedDispatcher.onBackPressed(); isEnabled = true
                }
            }
        })
        val saved = getSharedPreferences("gritfit_shell", MODE_PRIVATE).getString("server_url", DeviceSecrets(this).baseUrl()).orEmpty()
        val address = runCatching { ServerPolicy.normalize(saved, BuildConfig.DEBUG) }.getOrDefault("")
        if (address.isEmpty()) showServerSetup() else openApp(address, notificationRoute(intent))
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent); setIntent(intent)
        if (server.isNotEmpty()) web?.loadUrl("$server/#${notificationRoute(intent)}")
    }

    private fun notificationRoute(intent: Intent): String =
        intent.getStringExtra("route")?.takeIf { it in setOf("home", "coach", "schedule") } ?: "home"
    private fun px(value: Int) = (value * resources.displayMetrics.density).toInt()
    private fun insets(view: View) {
        ViewCompat.setOnApplyWindowInsetsListener(view) { target, window ->
            val bars = window.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime())
            target.setPadding(bars.left, bars.top, bars.right, bars.bottom); window
        }
    }

    private fun showServerSetup() {
        mediaPermission?.deny(); mediaPermission = null
        web?.apply { stopLoading(); destroy() }; web = null
        val outer = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(246,247,249)) }
        insets(outer)
        val form = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(px(24),px(36),px(24),px(24)) }
        fun text(value: String, size: Float) { form.addView(TextView(this).apply {
            text = value; textSize = size; setTextColor(Color.rgb(32,42,54)); setPadding(0,px(8),0,px(12))
        }) }
        text("gritfit.", 38f)
        text("Your commitment, on your phone.", 26f)
        text("Open your Gritfit server to use your dashboard, sessions, recovery coach and settings. Phone data and notifications stay optional.", 17f)
        text("Gritfit server address", 15f)
        val address = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
            setSingleLine(); hint = "https://your-gritfit-server"
            setText(getSharedPreferences("gritfit_shell", MODE_PRIVATE).getString("server_url", ""))
        }
        form.addView(address)
        val error = TextView(this).apply { setTextColor(Color.rgb(165,62,55)); setPadding(0,px(8),0,px(8)) }
        form.addView(error)
        form.addView(Button(this).apply { text = "Open Gritfit"; setOnClickListener {
            try {
                val chosen = ServerPolicy.normalize(address.text.toString(), BuildConfig.DEBUG)
                val changing = server.isNotEmpty() && server != chosen
                val connect = {
                    if (changing) { BackgroundWork.forget(this@FullAppActivity); CookieManager.getInstance().removeAllCookies(null) }
                    getSharedPreferences("gritfit_shell", MODE_PRIVATE).edit().putString("server_url",chosen).apply()
                    openApp(chosen)
                }
                if (changing) AlertDialog.Builder(this@FullAppActivity).setTitle("Change your Gritfit server?")
                    .setMessage("This removes this phone's pairing and sign-in. Your account remains on the previous server.")
                    .setPositiveButton("Change server") { _, _ -> connect() }.setNegativeButton("Keep current server",null).show()
                else connect()
            } catch (e: IllegalArgumentException) { error.text = e.message }
        } })
        text("Free setup: run Gritfit on your own computer and paste its HTTPS sharing address here. The computer must stay running. A temporary demo address can change when sharing restarts.", 15f)
        if (BuildConfig.DEBUG) text("For local Wi-Fi testing, this debug APK also accepts a private address such as http://192.168.1.20:8000. Both devices must share a trusted network; HTTP is unencrypted. The release app requires HTTPS.", 14f)
        if (server.isNotEmpty()) form.addView(Button(this).apply { text = "Return to current server"; setOnClickListener { openApp(server) } })
        outer.addView(ScrollView(this).apply { addView(form) }, LinearLayout.LayoutParams(-1,-1)); setContentView(outer)
    }

    @Suppress("SetJavaScriptEnabled")
    private fun openApp(address: String, route: String = "home") {
        web?.apply { stopLoading(); destroy() }; server = address
        val layout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.WHITE) }; insets(layout)
        val toolbar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(px(12),0,px(8),0) }
        nativeToolbar = toolbar
        toolbar.addView(TextView(this).apply {
            text = "gritfit."; textSize = 24f; setTextColor(Color.rgb(32,42,54)); setPadding(px(4),px(12),0,px(10))
            setOnClickListener { web?.loadUrl("$server/#home") }
        }, LinearLayout.LayoutParams(0,-2,1f))
        toolbar.addView(Button(this).apply { text = "Phone"; contentDescription = "Phone permissions and reminders"
            setOnClickListener { startActivity(Intent(this@FullAppActivity, DeviceSettingsActivity::class.java)) } })
        toolbar.addView(Button(this).apply { text = "Server"; contentDescription = "Change Gritfit server"
            setOnClickListener { showServerSetup() } })
        layout.addView(toolbar)
        progress = ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal).apply { max = 100; isIndeterminate = false }
        layout.addView(progress, LinearLayout.LayoutParams(-1,px(3)))
        errorPanel = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(px(24),px(24),px(24),px(20)); visibility = View.GONE }
        errorText = TextView(this).apply { textSize = 17f }; errorPanel.addView(errorText)
        errorPanel.addView(Button(this).apply { text = "Try again"; setOnClickListener { web?.loadUrl("$server/#home") } })
        layout.addView(errorPanel)
        val browser = WebView(this); web = browser; browser.setBackgroundColor(Color.rgb(246,247,249))
        browser.settings.apply {
            javaScriptEnabled = true; domStorageEnabled = true; allowFileAccess = false; allowContentAccess = false
            javaScriptCanOpenWindowsAutomatically = false; setSupportMultipleWindows(false)
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            mediaPlaybackRequiresUserGesture = true; setGeolocationEnabled(false); safeBrowsingEnabled = true
            userAgentString += " GritfitAndroid/${BuildConfig.VERSION_NAME}"
        }
        CookieManager.getInstance().apply { setAcceptCookie(true); setAcceptThirdPartyCookies(browser,false) }
        if (BuildConfig.DEBUG) WebView.setWebContentsDebuggingEnabled(true)
        browser.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val url = request.url.toString()
                if (ServerPolicy.sameOrigin(server,url)) return false
                if (request.isForMainFrame && request.hasGesture() && ServerPolicy.externalLink(url)) {
                    runCatching { startActivity(Intent(Intent.ACTION_VIEW, request.url).addCategory(Intent.CATEGORY_BROWSABLE)) }
                }
                return true
            }
            override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                mediaPermission?.deny(); mediaPermission = null
                errorPanel.visibility = View.GONE; view.visibility = View.VISIBLE; progress.visibility = View.VISIBLE
            }
            override fun onPageFinished(view: WebView, url: String) {
                CookieManager.getInstance().flush()
                if (trustedPage() && errorPanel.visibility != View.VISIBLE) nativeToolbar?.visibility = View.GONE
            }
            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame) showConnectionError("Can't reach your Gritfit server. Check Wi-Fi and make sure the server is running.")
            }
            override fun onReceivedHttpError(view: WebView, request: WebResourceRequest, response: WebResourceResponse) {
                if (request.isForMainFrame && response.statusCode >= 400) showConnectionError("Your server returned an error (${response.statusCode}). Try again or check its address.")
            }
            override fun onReceivedSslError(view: WebView, handler: android.webkit.SslErrorHandler, error: android.net.http.SslError) {
                handler.cancel(); showConnectionError("Your server's secure connection could not be verified. Check its HTTPS address and certificate.")
            }
        }
        browser.webChromeClient = object : WebChromeClient() {
            override fun onJsAlert(view: WebView, url: String, message: String, result: JsResult): Boolean {
                if (!ServerPolicy.sameOrigin(server,url)) { result.cancel(); return true }
                AlertDialog.Builder(this@FullAppActivity).setMessage(message).setPositiveButton("OK") { _, _ -> result.confirm() }
                    .setOnCancelListener { result.cancel() }.show(); return true
            }
            override fun onJsConfirm(view: WebView, url: String, message: String, result: JsResult): Boolean {
                if (!ServerPolicy.sameOrigin(server,url)) { result.cancel(); return true }
                AlertDialog.Builder(this@FullAppActivity).setMessage(message).setPositiveButton("Continue") { _, _ -> result.confirm() }
                    .setNegativeButton("Go back") { _, _ -> result.cancel() }.setOnCancelListener { result.cancel() }.show(); return true
            }
            override fun onProgressChanged(view: WebView, value: Int) { progress.progress = value; if (value == 100) progress.visibility = View.GONE }
            override fun onPermissionRequest(request: PermissionRequest) {
                runOnUiThread {
                    if (!trustedPage() || !ServerPolicy.sameOrigin(server,request.origin.toString()) ||
                        request.resources.toSet() != setOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE) || mediaPermission != null) request.deny()
                    else if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED)
                        request.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
                    else { mediaPermission = request; microphone.launch(Manifest.permission.RECORD_AUDIO) }
                }
            }
            override fun onPermissionRequestCanceled(request: PermissionRequest) { if (mediaPermission == request) mediaPermission = null }
            override fun onShowFileChooser(view: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
                if (!trustedPage()) return false
                filePicker?.onReceiveValue(null); filePicker = callback
                return try {
                    val picker = Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*")
                    val recorder = Intent(android.provider.MediaStore.Audio.Media.RECORD_SOUND_ACTION)
                    val chooser = Intent.createChooser(picker,"Choose your voice recording")
                    if (recorder.resolveActivity(packageManager) != null) chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS,arrayOf(recorder))
                    chooseFile.launch(chooser); true
                } catch (_: Exception) { filePicker = null; callback.onReceiveValue(null); true }
            }
        }
        browser.setDownloadListener { _, _, _, _, _ -> Toast.makeText(this,"Use Gritfit's Export button to save your records on this phone.",Toast.LENGTH_LONG).show() }
        if (WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) {
            WebViewCompat.addWebMessageListener(browser,"GritfitAndroid",setOf(server)) { _, message, origin, mainFrame, reply ->
                if (mainFrame && trustedPage() && ServerPolicy.sameOrigin(server,origin.toString())) handleNative(message.data ?: "",reply)
            }
        } else Toast.makeText(this,"Update Android System WebView to connect phone data and save exports. The main app remains available.",Toast.LENGTH_LONG).show()
        layout.addView(browser,LinearLayout.LayoutParams(-1,0,1f)); setContentView(layout); browser.loadUrl("$server/#$route")
    }

    private fun showConnectionError(message: String) {
        nativeToolbar?.visibility = View.VISIBLE
        errorText.text = message; errorPanel.visibility = View.VISIBLE; web?.visibility = View.GONE; progress.visibility = View.GONE
    }
    private fun trustedPage() = web?.url?.let { ServerPolicy.sameOrigin(server,it) } == true
    private fun respond(reply: JavaScriptReplyProxy, id: String, result: JSONObject?, error: String? = null) {
        if (!trustedPage()) return
        val response = JSONObject().put("id",id).put("ok",error == null)
        if (error == null) response.put("result",result ?: JSONObject()) else response.put("error",error)
        runCatching { reply.postMessage(response.toString()) }
    }
    private fun nativeStatus(): JSONObject {
        val paired = DeviceSecrets(this).let { it.baseUrl() == server && it.token().isNotEmpty() }
        val preferences = getSharedPreferences("gritfit_worker",MODE_PRIVATE)
        return JSONObject().put("platform","android").put("paired",paired).put("server_url",server)
            .put("usage_permission",UsageCollector.hasPermission(this))
            .put("health_available",HealthConnectClient.getSdkStatus(this) == HealthConnectClient.SDK_AVAILABLE)
            .put("background_sync",preferences.getBoolean("enabled",false)).put("notifications_allowed",ReminderNotifications.allowed(this))
            .put("reminders_enabled",preferences.getBoolean("reminders_enabled",false))
    }
    private fun handleNative(raw: String, reply: JavaScriptReplyProxy) {
        var id = ""
        try {
            require(raw.length <= 8_500_000) { "The request is too large." }
            val request = JSONObject(raw); id = request.getString("id")
            require(id.matches(Regex("[A-Za-z0-9_-]{1,80}"))) { "Invalid request ID." }
            when (request.getString("action")) {
                "status" -> respond(reply,id,nativeStatus())
                "pair" -> {
                    val token = request.getString("token")
                    require(token.matches(Regex("[A-Za-z0-9_-]{32,200}"))) { "Invalid pairing token." }
                    if (DeviceSecrets(this).token().isNotEmpty()) BackgroundWork.forget(this)
                    DeviceSecrets(this).save(server,token)
                    if (UsageCollector.hasPermission(this)) DeviceSecrets(this).startObserving()
                    respond(reply,id,nativeStatus())
                }
                "sync" -> lifecycleScope.launch {
                    try {
                        check(DeviceSecrets(this@FullAppActivity).baseUrl() == server) { "Connect this phone to the current server first." }
                        val summary = withContext(Dispatchers.IO) { CompanionSync(this@FullAppActivity).run(true) }
                        respond(reply,id,JSONObject().put("summary",summary))
                    } catch (e: Exception) {
                        if (e is CancellationException) throw e
                        respond(reply,id,null,e.message ?: "Phone sync failed.")
                    }
                }
                "permissions" -> { startActivity(Intent(this,DeviceSettingsActivity::class.java)); respond(reply,id,nativeStatus()) }
                "forget" -> { BackgroundWork.forget(this); respond(reply,id,nativeStatus()) }
                "server_settings" -> { respond(reply,id,JSONObject().put("opened",true)); showServerSetup() }
                "notification_permission" -> {
                    check(notificationReply == null) { "A permission request is already open." }
                    if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                        notificationReply = id to reply; notifications.launch(Manifest.permission.POST_NOTIFICATIONS)
                    } else {
                        getSharedPreferences("gritfit_worker",MODE_PRIVATE).edit().putBoolean("reminders_enabled",true).apply()
                        BackgroundWork.configure(this); BackgroundWork.refreshReminders(this)
                        respond(reply,id,JSONObject().put("granted",ReminderNotifications.allowed(this)))
                    }
                }
                "save_file" -> {
                    check(saveRequest == null) { "Finish the previous export first." }
                    require(request.getString("mime") == "application/json") { "Only Gritfit JSON exports are supported." }
                    val filename = request.getString("filename")
                    require(filename.matches(Regex("[A-Za-z0-9_.-]{1,100}\.json"))) { "Invalid export filename." }
                    val bytes = request.getString("text").toByteArray(Charsets.UTF_8)
                    require(bytes.size <= 8_388_608) { "The export exceeds the phone's 8 MB limit." }
                    saveRequest = SaveRequest(id,reply,bytes)
                    try {
                        saveFile.launch(Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                            .setType("application/json").putExtra(Intent.EXTRA_TITLE,filename))
                    } catch (e: Exception) { saveRequest = null; throw e }
                }
                else -> throw IllegalArgumentException("Unsupported phone action.")
            }
        } catch (e: Exception) { respond(reply,id,null,e.message ?: "Phone action failed.") }
    }

    override fun onResume() {
        super.onResume(); web?.onResume()
        if (UsageCollector.hasPermission(this)) DeviceSecrets(this).startObserving() else DeviceSecrets(this).stopObserving()
        BackgroundWork.refreshReminders(this)
    }
    override fun onPause() { web?.onPause(); CookieManager.getInstance().flush(); super.onPause() }
    override fun onDestroy() {
        mediaPermission?.deny(); filePicker?.onReceiveValue(null)
        web?.apply { stopLoading(); destroy() }; web = null; super.onDestroy()
    }
}
