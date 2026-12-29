package `in`.gritfit.companion

import android.Manifest
import android.app.AlertDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Process
import android.provider.OpenableColumns
import android.util.Base64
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
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import androidx.webkit.WebViewAssetLoader
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.ByteArrayInputStream

private typealias AppReply = (String) -> Unit

/** Complete Gritfit interface; native phone access is bound to one chosen server origin. */
class FullAppActivity : ComponentActivity() {
    private var web: WebView? = null
    private var localPort: WebMessagePort? = null
    private val supportsListener by lazy { WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER) }

    // API 28 ships with WebMessagePort. Give only the bundled main document
    // a port, scoped to its exact origin. Never expose a JavascriptInterface.
    private fun attachLocalPort(view: WebView, url: String) {
        if (supportsListener || !onDevice || web !== view || !trustedPage() ||
            url.substringBefore('#') != WorkspaceMode.START || localPort != null) return
        try {
            val ports = view.createWebMessageChannel()
            val host = ports[0]
            localPort = host
            host.setWebMessageCallback(object : WebMessagePort.WebMessageCallback() {
                override fun onMessage(port: WebMessagePort, message: WebMessage) {
                    if (localPort !== host || web !== view || !onDevice || !trustedPage()) return
                    handleNative(message.data ?: "") { value ->
                        if (localPort === host && web === view && onDevice && trustedPage())
                            host.postMessage(WebMessage(value))
                    }
                }
            })
            view.postWebMessage(WebMessage("gritfit:local", arrayOf(ports[1])), Uri.parse(WorkspaceMode.ORIGIN))
        } catch (_: Exception) { showWebViewUpdate() }
    }
    private var server = ""
    private val onDevice get() = WorkspaceMode.local(this)
    private val bundledAssets by lazy { WebViewAssetLoader.Builder()
        .addPathHandler("/assets/",WebViewAssetLoader.AssetsPathHandler(this)).build() }
    private var nativeToolbar: View? = null
    private lateinit var progress: ProgressBar
    private lateinit var errorPanel: LinearLayout
    private lateinit var errorText: TextView
    private var mediaPermission: PermissionRequest? = null
    private var filePicker: ValueCallback<Array<Uri>>? = null
    private var filePickerJson = false
    private var notificationReply: Pair<String, AppReply>? = null
    private data class SaveRequest(val id: String, val reply: AppReply, val bytes: ByteArray)
    private var saveRequest: SaveRequest? = null
    private data class CaptureRequest(val id:String,val reply:AppReply,val windowId:String,val activity:String,val phase:String)
    private var captureRequest:CaptureRequest?=null
    private var speechPermissionReply:Pair<String,AppReply>?=null
    private fun coachEvent(detail:JSONObject) { runOnUiThread {
        if(trustedPage()) {
            web?.evaluateJavascript("window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:"+detail.toString()+"}));",null)
            if(detail.optString("source")=="tts" && detail.optString("status") in setOf("speaking","speech_done","error")) {
                val voice=JSONObject(detail.toString()).put("status",when(detail.optString("status")){"speaking"->"speaking";"speech_done"->"done";else->"error"})
                web?.evaluateJavascript("window.dispatchEvent(new CustomEvent('gritfit:voice',{detail:"+voice.toString()+"}));",null)
            }
        }
    } }
    private val coachVoice by lazy { CoachVoice(this,::coachEvent) }
    private val gnaniAssistant by lazy { GnaniAssistant(this,::coachEvent) }
    private var coachActivationDialog:AlertDialog?=null
    private fun startCoachListening() {
        if(onDevice && gnaniAssistant.speechAvailable())gnaniAssistant.startListening() else coachVoice.start()
    }
    private val capturePhoto=registerForActivityResult(ActivityResultContracts.StartActivityForResult()){ result ->
        val pending=captureRequest;captureRequest=null
        if(pending!=null && trustedPage() && onDevice){
            if(result.resultCode!=RESULT_OK){respond(pending.reply,pending.id,JSONObject().put("status","cancelled").put("phase",pending.phase))}
            else lifecycleScope.launch {
                try {
                    val assessment=JSONObject(result.data?.getStringExtra("assessment") ?: "{}")
                        .put("window_id",pending.windowId).put("activity",pending.activity).put("phase",pending.phase)
                    val saved=withContext(Dispatchers.IO){LocalWorkspace(this@FullAppActivity).request("/device/photo-assessment","POST",assessment,true)}
                    if(saved.getInt("status") !in 200..299)throw IllegalStateException(saved.optJSONObject("body")?.optString("detail") ?: "This session is not available for that capture.")
                    respond(pending.reply,pending.id,assessment)
                }catch(error:Exception){if(error is CancellationException)throw error;respond(pending.reply,pending.id,null,error.message ?: "Photo assessment could not be recorded.")}
            }
        }
    }

    private val microphone = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        speechPermissionReply?.let { (id,reply) ->
            speechPermissionReply=null
            if(granted && trustedPage())try{startCoachListening();respond(reply,id,JSONObject().put("listening",true))}catch(e:Exception){respond(reply,id,null,e.message ?: "Speech could not start.")}
            else respond(reply,id,null,"Microphone access was not granted. You can still use text.")
        }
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
        val callback = filePicker; filePicker = null
        val json = filePickerJson
        val uri = if (result.resultCode == RESULT_OK) result.data?.data else null
        val source = web
        if (callback != null) {
            if (uri == null || !trustedPage()) callback.onReceiveValue(null)
            else lifecycleScope.launch {
                val allowed = withContext(Dispatchers.IO) { selectedFileAllowed(uri,json) }
                val current = allowed && web === source && trustedPage()
                callback.onReceiveValue(if (current) arrayOf(uri) else null)
                if (!allowed) Toast.makeText(this@FullAppActivity,if (json) "Choose a Gritfit JSON backup under 8 MB." else "Choose an audio recording under 2 MB from your phone's audio picker.",Toast.LENGTH_LONG).show()
            }
        }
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
        applyAppearance(getSharedPreferences("gritfit_ui",MODE_PRIVATE).getString("appearance","system").orEmpty())
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                fun navigateBack() {
                    if (web?.canGoBack() == true) web?.goBack() else {
                        isEnabled = false; onBackPressedDispatcher.onBackPressed(); isEnabled = true
                    }
                }
                val current=web
                if(current==null || !trustedPage()){navigateBack();return}
                current.evaluateJavascript("(function(){var close=document.querySelector('#g8-layer .g8-sheet [data-act=close]');if(!close)return false;close.click();return true;})()") { closed ->
                    if(web===current && !isFinishing && closed!="true")navigateBack()
                }
            }
        })
        if (onDevice) { openApp(WorkspaceMode.ORIGIN,notificationRoute(intent)); return }
        val saved = getSharedPreferences("gritfit_shell", MODE_PRIVATE).getString("server_url", DeviceSecrets(this).baseUrl()).orEmpty()
        val address = runCatching { ServerPolicy.normalize(saved, BuildConfig.DEBUG) }.getOrDefault("")
        if (address.isEmpty()) showServerSetup() else openApp(address, notificationRoute(intent))
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent); setIntent(intent)
        if (server.isNotEmpty()) web?.loadUrl(appAddress(notificationRoute(intent)))
    }

    private fun notificationRoute(intent: Intent): String {
        val route=when(intent.getStringExtra("route")){"coach"->"coach";"schedule","plan"->"plan";else->"today"}
        val session=intent.getStringExtra("session_id").orEmpty()
        val action=intent.getStringExtra("session_action").orEmpty().takeIf { it in setOf("start","move","unwell") } ?: ""
        return if(session.matches(Regex("[A-Za-z0-9_-]{1,160}"))) route+"?session="+Uri.encode(session)+"&action="+action else route
    }
    private fun px(value: Int) = (value * resources.displayMetrics.density).toInt()
    @Suppress("DEPRECATION")
    private fun applyAppearance(mode:String) {
        val dark=mode=="dark" || (mode=="system" && resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK==Configuration.UI_MODE_NIGHT_YES)
        val colour=if(dark)Color.rgb(17,20,22)else Color.rgb(242,243,243)
        window.statusBarColor=colour;window.navigationBarColor=colour
        val light=View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        window.decorView.systemUiVisibility=if(dark)window.decorView.systemUiVisibility and light.inv()else window.decorView.systemUiVisibility or light
        web?.setBackgroundColor(colour)
    }
    private fun appAddress(route: String = "today") = if (onDevice) "${WorkspaceMode.START}#$route" else "$server/#$route"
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
        text("Choose where your plan lives.", 26f)
        text("The complete everyday app works on this phone. A separate server is optional for people who already run one.", 17f)
        form.addView(Button(this).apply { text = "Use Gritfit on this phone"; setOnClickListener {
            if (!onDevice) BackgroundWork.forget(this@FullAppActivity)
            WorkspaceMode.select(this@FullAppActivity,true); openApp(WorkspaceMode.ORIGIN)
        } })
        text("Optional: connect a separate server", 21f)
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
                    val openChosen = {
                        WorkspaceMode.select(this@FullAppActivity,false)
                        getSharedPreferences("gritfit_shell", MODE_PRIVATE).edit().putString("server_url",chosen).apply()
                        openApp(chosen)
                    }
                    if (changing) {
                        BackgroundWork.forget(this@FullAppActivity)
                        CookieManager.getInstance().removeAllCookies {
                            CookieManager.getInstance().flush()
                            openChosen()
                        }
                    } else openChosen()
                }
                if (changing) AlertDialog.Builder(this@FullAppActivity).setTitle("Change your Gritfit server?")
                    .setMessage("This removes this phone's pairing and sign-in. Your account remains on the previous server.")
                    .setPositiveButton("Change server") { _, _ -> connect() }.setNegativeButton("Keep current server",null).show()
                else connect()
            } catch (e: IllegalArgumentException) { error.text = e.message }
        } })
        text("Server mode needs its host to stay running. The default phone workspace works without a laptop, server address or internet connection.", 15f)
        if (BuildConfig.DEBUG) text("For local Wi-Fi testing, this debug APK also accepts a private address such as http://192.168.1.20:8000. Both devices must share a trusted network; HTTP is unencrypted. The release app requires HTTPS.", 14f)
        if (server.isNotEmpty()) form.addView(Button(this).apply { text = "Return to current server"; setOnClickListener { openApp(server) } })
        outer.addView(ScrollView(this).apply { addView(form) }, LinearLayout.LayoutParams(-1,-1)); setContentView(outer)
    }

    @Suppress("SetJavaScriptEnabled")
    private fun openApp(address: String, route: String = "home") {
        localPort?.close(); localPort = null
        web?.apply { stopLoading(); destroy() }; server = address
        val layout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.WHITE) }; insets(layout)
        val toolbar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(px(12),0,px(8),0) }
        nativeToolbar = toolbar
        toolbar.addView(TextView(this).apply {
            text = "gritfit."; textSize = 24f; setTextColor(Color.rgb(32,42,54)); setPadding(px(4),px(12),0,px(10))
            setOnClickListener { web?.loadUrl(appAddress()) }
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
        errorPanel.addView(Button(this).apply { text = "Try again"; setOnClickListener { web?.loadUrl(appAddress()) } })
        layout.addView(errorPanel)
        val browser = WebView(this); web = browser; browser.setBackgroundColor(Color.rgb(246,247,249))
        browser.settings.apply {
            javaScriptEnabled = true; domStorageEnabled = true; allowFileAccess = false; allowContentAccess = false
            javaScriptCanOpenWindowsAutomatically = false; setSupportMultipleWindows(false)
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            mediaPlaybackRequiresUserGesture = true; setGeolocationEnabled(false); safeBrowsingEnabled = true
            userAgentString += " GritfitAndroid/${BuildConfig.VERSION_NAME}" + if (onDevice) " GritfitLocal" else ""
        }
        CookieManager.getInstance().apply { setAcceptCookie(true); setAcceptThirdPartyCookies(browser,false) }
        if (BuildConfig.DEBUG) WebView.setWebContentsDebuggingEnabled(true)
        browser.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? {
                if (!onDevice) return null
                if (!ServerPolicy.sameOrigin(WorkspaceMode.ORIGIN,request.url.toString())) return localResponse(403,JSONObject().put("detail","External requests are unavailable in the phone workspace."))
                if (request.url.path?.startsWith("/api/") == true) return localApiResource(request)
                return bundledAssets.shouldInterceptRequest(request.url)?.apply {
                    responseHeaders = mapOf("Content-Security-Policy" to "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'", "X-Content-Type-Options" to "nosniff")
                } ?: localResponse(404,JSONObject().put("detail","This page is not included in Gritfit."))
            }
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val url = request.url.toString()
                if (ServerPolicy.sameOrigin(server,url)) return false
                if (request.isForMainFrame && request.hasGesture() && ServerPolicy.externalLink(url)) {
                    runCatching { startActivity(Intent(Intent.ACTION_VIEW, request.url).addCategory(Intent.CATEGORY_BROWSABLE)) }
                }
                return true
            }
            override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                localPort?.close(); localPort = null
                mediaPermission?.deny(); mediaPermission = null
                filePicker?.onReceiveValue(null); filePicker = null
                errorPanel.visibility = View.GONE; view.visibility = View.VISIBLE; progress.visibility = View.VISIBLE
            }
            override fun onPageFinished(view: WebView, url: String) {
                CookieManager.getInstance().flush()
                attachLocalPort(view,url)
                if (trustedPage() && errorPanel.visibility != View.VISIBLE) nativeToolbar?.visibility = View.GONE
            }
            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame) showConnectionError(if(onDevice)"This bundled Gritfit page could not open. Try again or update Android System WebView; your saved workspace is preserved." else "Can't reach your Gritfit server. Check Wi-Fi and make sure the server is running.")
            }
            override fun onReceivedHttpError(view: WebView, request: WebResourceRequest, response: WebResourceResponse) {
                if (request.isForMainFrame && response.statusCode >= 400) showConnectionError(if(onDevice)"A bundled page is unavailable (${response.statusCode}). Your saved workspace is preserved." else "Your server returned an error (${response.statusCode}). Try again or check its address.")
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
                if (params.mode != FileChooserParams.MODE_OPEN) { callback.onReceiveValue(null); return true }
                filePicker?.onReceiveValue(null); filePicker = callback
                filePickerJson = params.acceptTypes.any { it == "application/json" || it == ".json" }
                return try {
                    val picker = Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType(if (filePickerJson) "application/json" else "audio/*")
                    val recorder = Intent(android.provider.MediaStore.Audio.Media.RECORD_SOUND_ACTION)
                    val chooser = Intent.createChooser(picker,"Choose your voice recording")
                    if (!filePickerJson && recorder.resolveActivity(packageManager) != null) chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS,arrayOf(recorder))
                    chooseFile.launch(chooser); true
                } catch (_: Exception) { filePicker = null; callback.onReceiveValue(null); true }
            }
        }
        browser.setDownloadListener { _, _, _, _, _ -> Toast.makeText(this,"Use Gritfit's Export button to save your records on this phone.",Toast.LENGTH_LONG).show() }
        if (WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) {
            WebViewCompat.addWebMessageListener(browser,"GritfitAndroid",setOf(server)) { _, message, origin, mainFrame, reply ->
                if (mainFrame && trustedPage() && ServerPolicy.sameOrigin(server,origin.toString())) handleNative(message.data ?: "") { reply.postMessage(it) }
            }
        } else if (!onDevice) Toast.makeText(this,"Update Android System WebView to connect phone data and save exports. The main app remains available.",Toast.LENGTH_LONG).show()
        layout.addView(browser,LinearLayout.LayoutParams(-1,0,1f)); setContentView(layout); browser.loadUrl(appAddress(route))
    }

    private fun showConnectionError(message: String) {
        nativeToolbar?.visibility = View.VISIBLE
        errorText.text = message; errorPanel.visibility = View.VISIBLE; web?.visibility = View.GONE; progress.visibility = View.GONE
    }
    private fun showWebViewUpdate() {
        web?.apply{stopLoading();destroy()};web=null
        val layout=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(px(24),px(40),px(24),px(24));setBackgroundColor(Color.WHITE)}
        insets(layout)
        layout.addView(TextView(this).apply{text="Update Android System WebView";textSize=25f;setTextColor(Color.rgb(23,26,28))})
        layout.addView(TextView(this).apply{text="This Android phone's web component is too old for Gritfit's secure local connection. Update Android System WebView or Chrome through Google Play, then reopen Gritfit. Your saved records are preserved.";textSize=16f;setPadding(0,px(20),0,px(20))})
        layout.addView(Button(this).apply{text="Open Android System WebView in Google Play";setOnClickListener{
            runCatching{startActivity(Intent(Intent.ACTION_VIEW,Uri.parse("market://details?id=com.google.android.webview")))}
                .onFailure{runCatching{startActivity(Intent(Intent.ACTION_VIEW,Uri.parse("https://play.google.com/store/apps/details?id=com.google.android.webview")))}}
        }})
        layout.addView(Button(this).apply{text="Try again after updating";setOnClickListener{openApp(WorkspaceMode.ORIGIN,"today")}})
        setContentView(ScrollView(this).apply{addView(layout)})
    }
    private fun localResponse(status: Int, body: JSONObject): WebResourceResponse = WebResourceResponse(
        "application/json","UTF-8",status,if (status in 200..299) "OK" else "Error",
        mapOf("Cache-Control" to "no-store","X-Content-Type-Options" to "nosniff"),ByteArrayInputStream(body.toString().toByteArray(Charsets.UTF_8)))
    private fun localApiResource(request: WebResourceRequest): WebResourceResponse = try {
        if (request.method != "GET") localResponse(405,JSONObject().put("detail","Use the local app connection for this action."))
        else {
            val result = LocalWorkspace(this).request(request.url.path.orEmpty().removePrefix("/api"))
            val status = result.getInt("status"); val body = result.optJSONObject("body") ?: JSONObject()
            val encoded = body.optString("base64",body.optString("audio_base64"))
            if (status in 200..299 && request.url.path == "/api/voice" && encoded.isNotEmpty())
                WebResourceResponse(body.optString("mime","audio/wav"),null,200,"OK",mapOf("Cache-Control" to "no-store"),ByteArrayInputStream(Base64.decode(encoded,Base64.DEFAULT)))
            else localResponse(status,body)
        }
    } catch (_: Exception) { localResponse(503,JSONObject().put("detail","Your phone workspace could not be opened. Its saved data has been preserved.")) }
    private fun selectedFileAllowed(uri: Uri, json: Boolean): Boolean = runCatching {
        val provider = uri.authority?.let { packageManager.resolveContentProvider(it,0) }
        val mime = contentResolver.getType(uri)
        var size: Long? = null
        var name: String? = null
        contentResolver.query(uri,arrayOf(OpenableColumns.SIZE,OpenableColumns.DISPLAY_NAME),null,null,null)?.use { cursor ->
            val column = cursor.getColumnIndex(OpenableColumns.SIZE)
            val title = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            if (cursor.moveToFirst()) {
                if (column >= 0 && !cursor.isNull(column)) size = cursor.getLong(column).takeIf { it >= 0 }
                if (title >= 0 && !cursor.isNull(title)) name = cursor.getString(title)
            }
        }
        if (json) AudioUploadPolicy.acceptsBackup(uri.scheme,mime,name,size,provider?.applicationInfo?.uid,Process.myUid())
        else AudioUploadPolicy.accepts(uri.scheme,mime,size,provider?.applicationInfo?.uid,Process.myUid())
    }.getOrDefault(false)
    private fun trustedPage() = web?.url?.let { ServerPolicy.sameOrigin(server,it) } == true
    private fun respond(reply: AppReply, id: String, result: JSONObject?, error: String? = null) {
        if (!trustedPage()) return
        val response = JSONObject().put("id",id).put("ok",error == null)
        if (error == null) response.put("result",result ?: JSONObject()) else response.put("error",error)
        runCatching { reply(response.toString()) }
    }
    private fun nativeStatus(): JSONObject {
        val paired = onDevice || DeviceSecrets(this).let { it.baseUrl() == server && it.token().isNotEmpty() }
        val preferences = getSharedPreferences("gritfit_worker",MODE_PRIVATE)
        val speech=coachVoice.status()
        val gnani=if(onDevice)gnaniAssistant.status() else JSONObject().put("enabled",false)
        val sms=AccountabilitySms.capability(this)
        return JSONObject().put("platform","android").put("paired",paired).put("server_url",server)
            .put("mode",if (onDevice) "local" else "server").put("on_device",onDevice)
            .put("usage_permission",UsageCollector.hasPermission(this))
            .put("health_available",HealthConnectClient.getSdkStatus(this) == HealthConnectClient.SDK_AVAILABLE)
            .put("background_sync",preferences.getBoolean("enabled",false)).put("notifications_allowed",ReminderNotifications.allowed(this))
            .put("reminders_enabled",preferences.getBoolean("reminders_enabled",false))
            .put("speech",speech).put("camera_available",packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY))
            .put("gnani",gnani).put("sms",sms)
            .put("readiness",NativeReadiness.snapshot(this,speech,gnani,sms,onDevice))
    }
    private fun handleNative(raw: String, reply: AppReply) {
        var id = ""
        try {
            require(raw.length <= 8_500_000) { "The request is too large." }
            val request = JSONObject(raw); id = request.getString("id")
            require(id.matches(Regex("[A-Za-z0-9_-]{1,80}"))) { "Invalid request ID." }
            when (request.getString("action")) {
                "appearance" -> {
                    val mode=request.optString("mode","system")
                    require(mode in setOf("light","dark","system")){"Choose light, dark or system appearance."}
                    getSharedPreferences("gritfit_ui",MODE_PRIVATE).edit().putString("appearance",mode).apply()
                    applyAppearance(mode);respond(reply,id,JSONObject().put("mode",mode))
                }
                "camera_assess" -> {
                    check(onDevice){"Private photo assessment is available in the phone workspace."}
                    check(captureRequest==null){"Finish the current camera check-in first."}
                    val windowId=request.getString("window_id");val activity=ActivityEvidencePolicy.normalize(request.getString("activity"));val phase=request.getString("phase")
                    require(windowId.matches(Regex("[A-Za-z0-9_-]{1,160}")) && activity in setOf("gym","home","walk","run","custom") && phase in setOf("start","end")){"Choose a current session and activity before capturing."}
                    captureRequest=CaptureRequest(id,reply,windowId,activity,phase)
                    lifecycleScope.launch {
                        try {
                            val detail=withContext(Dispatchers.IO) { LocalWorkspace(this@FullAppActivity).device("/device/session",JSONObject().put("window_id",windowId)) }
                            val trustedSession=detail.optJSONObject("session") ?: detail
                            val trustedActivity=ActivityEvidencePolicy.normalize(trustedSession.optString("photo_context",trustedSession.optString("activity")))
                            require(trustedActivity==activity) { "Open the correct session before capturing." }
                            check(trustedPage() && captureRequest?.id==id) { "The camera request is no longer active." }
                            captureRequest=CaptureRequest(id,reply,windowId,trustedActivity,phase)
                            capturePhoto.launch(Intent(this@FullAppActivity,CameraAssessmentActivity::class.java).putExtra("window_id",windowId).putExtra("activity",trustedActivity).putExtra("phase",phase))
                        } catch(e:Exception) {
                            captureRequest=null
                            if(e is CancellationException)throw e
                            respond(reply,id,null,e.message ?: "The selected session could not open its camera check.")
                        }
                    }
                }
                "voice_catalog" -> { coachVoice.catalog { result,error -> respond(reply,id,result,error) } }
                "gnani_status" -> {check(onDevice){"Open your phone workspace to configure the AI coach."};respond(reply,id,gnaniAssistant.status())}
                "gnani_settings" -> {check(onDevice){"Open your phone workspace to configure the AI coach."};startActivity(Intent(this,GnaniSettingsActivity::class.java));respond(reply,id,JSONObject().put("opened",true))}
                "gnani_activate" -> {
                    check(onDevice && BuildConfig.COACH_PROXY_URL.isNotBlank()){"Private coach activation is unavailable in this build."}
                    check(coachActivationDialog?.isShowing!=true){"Finish the current coach privacy choice first."}
                    coachActivationDialog=ManagedCoachActivation.show(this,gnaniAssistant){result,error ->respond(reply,id,result,error)}
                }
                "coach_query" -> {
                    check(onDevice){"The contextual AI coach is available in the phone workspace."}
                    val words=request.getString("text").trim()
                    require(words.length in 1..1000){"Keep your message between one and a thousand characters."}
                    val sessionId=request.optString("session_id").takeIf { it.isNotBlank() }
                    require(sessionId==null || sessionId.matches(Regex("[A-Za-z0-9_-]{1,160}"))){"Choose a current session."}
                    val clientTurnId=request.optString("client_turn_id")
                    require(clientTurnId.matches(Regex("[A-Za-z0-9_-]{0,100}"))){"Invalid conversation request."}
                    lifecycleScope.launch {
                        try {val result=withContext(Dispatchers.IO){gnaniAssistant.query(words,sessionId,clientTurnId)};respond(reply,id,result)}
                        catch(e:Exception){
                            if(e is CancellationException)respond(reply,id,JSONObject().put("status",409).put("body",JSONObject().put("detail","This coach turn was cancelled.")))
                            else respond(reply,id,null,e.message ?: "Your coach could not finish. Please try again.")
                        }
                    }
                }
                "coach_cancel" -> {gnaniAssistant.cancel(request.optString("client_turn_id").takeIf { it.isNotBlank() });respond(reply,id,JSONObject().put("cancelled",true))}
                "reminder_test" -> { ScheduleAlarms.test(this);respond(reply,id,JSONObject().put("scheduled",true).put("delay_seconds",10)) }
                "reminder_settings" -> { startActivity(Intent(this,DeviceSettingsActivity::class.java));respond(reply,id,JSONObject().put("opened",true)) }
                "settle_up" -> settleUp(request.getString("agreement_id"),id,reply)
                "speech_start" -> {
                    check(speechPermissionReply==null && mediaPermission==null){"Finish the current microphone request first."}
                    if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED){startCoachListening();respond(reply,id,JSONObject().put("listening",true))}
                    else{speechPermissionReply=id to reply;microphone.launch(Manifest.permission.RECORD_AUDIO)}
                }
                "speech_stop" -> {gnaniAssistant.stopListening(true);coachVoice.finishListening();respond(reply,id,JSONObject().put("stopped",true))}
                "speech_cancel" -> {gnaniAssistant.stopListening(false);coachVoice.stop();respond(reply,id,JSONObject().put("stopped",true))}
                "speak" -> {
                    val gender=request.optString("voice_gender","female").lowercase();val style=request.optString("voice_style","warm").lowercase()
                    require(gender in setOf("male","female") && style in setOf("warm","energetic")){"Choose a supported voice preference."}
                    // Private/local/unknown replies stay on device. Cloud speech requires an explicit JSON false.
                    val localOnly=request.opt("local_only") != false
                    val voicePreferences=getSharedPreferences("gritfit_voice",MODE_PRIVATE)
                    val speechText=SpokenValues.pronounceName(request.getString("text"),voicePreferences.getString("name_spelling","").orEmpty(),voicePreferences.getString("name_pronunciation","").orEmpty())
                    voicePreferences.edit().putString("gender",gender).putString("style",style).putString("voice_id",request.optString("voice_id")).apply()
                    if(!localOnly && onDevice && gnaniAssistant.configured() && gnaniAssistant.status().optBoolean("enabled")){
                        coachVoice.stopSpeaking();gnaniAssistant.speak(speechText,gender,style){result,error -> respond(reply,id,result,error)}
                    }else{
                        gnaniAssistant.stopSpeaking();coachVoice.speak(speechText,gender,style,request.optString("voice_id").takeIf { it.isNotBlank() }){ result,error -> respond(reply,id,result,error) }
                    }
                }
                "stop_speaking" -> {gnaniAssistant.stopSpeaking();coachVoice.stopSpeaking();respond(reply,id,JSONObject().put("stopped",true))}
                "sms_preview" -> {
                    val text=request.getString("text");require(text.length in 1..1000) { "Choose a prepared agreement message." }
                    val parts=android.telephony.SmsManager.getDefault().divideMessage(text).size
                    respond(reply,id,JSONObject().put("parts",parts).put("max_parts",SmsPartsPolicy.MAX_PARTS).put("supported",parts<=SmsPartsPolicy.MAX_PARTS))
                }
                "sms_setup" -> {check(onDevice){"Friend SMS is available in the phone workspace."};startActivity(Intent(this,SmsSetupActivity::class.java));respond(reply,id,AccountabilitySms.capability(this))}
                "sms_process" -> {
                    check(onDevice){"Friend SMS is available in the phone workspace."}
                    lifecycleScope.launch {try {val count=withContext(Dispatchers.IO){AccountabilitySms.process(this@FullAppActivity)};respond(reply,id,JSONObject().put("attempted",count).put("sms",AccountabilitySms.capability(this@FullAppActivity)))}catch(e:Exception){if(e is CancellationException)throw e;respond(reply,id,null,e.message ?: "SMS channel is not ready.")}}
                }
                "api" -> {
                    check(onDevice) { "Local workspace access is unavailable in server mode." }
                    lifecycleScope.launch {
                        try {
                            val result = withContext(Dispatchers.IO) { LocalWorkspace(this@FullAppActivity).request(request,false) }
                            if(result.getInt("status") in 200..299 && request.optString("path")=="/v8/settings") {
                                result.optJSONObject("body")?.optJSONObject("state")?.optJSONObject("preferences")?.let { settings ->
                                    getSharedPreferences("gritfit_worker",MODE_PRIVATE).edit().putBoolean("voice_reminders",settings.optBoolean("spoken_reminders")).apply()
                                    getSharedPreferences("gritfit_voice",MODE_PRIVATE).edit()
                                        .putString("gender",settings.optString("voice_gender","female"))
                                        .putString("style",settings.optString("voice_style","warm"))
                                        .putString("voice_id",settings.optString("voice_id")).apply()
                                }
                            }
                            if(result.getInt("status") in 200..299 && request.optString("path") in setOf("/account","/account/reset","/import","/v8/account","/v8/import")){BackgroundWork.forget(this@FullAppActivity);gnaniAssistant.forget();coachVoice.stop();coachVoice.stopSpeaking();getSharedPreferences("gritfit_voice",MODE_PRIVATE).edit().remove("name_spelling").remove("name_pronunciation").apply()}
                            if(result.getInt("status") in 200..299 && request.optString("method","GET")!="GET") {
                                ScheduleAlarms.enqueueRebuild(this@FullAppActivity);BackgroundWork.refreshSms(this@FullAppActivity)
                            }
                            respond(reply,id,result)
                        } catch (error: Exception) {
                            if (error is CancellationException) throw error
                            respond(reply,id,null,error.message ?: "Your phone workspace could not be opened.")
                        }
                    }
                }
                "status" -> respond(reply,id,nativeStatus())
                "pair" -> {
                    check(!onDevice) { "This phone workspace needs no pairing token." }
                    val token = request.getString("token")
                    require(token.matches(Regex("[A-Za-z0-9_-]{32,200}"))) { "Invalid pairing token." }
                    if (DeviceSecrets(this).token().isNotEmpty()) BackgroundWork.forget(this)
                    DeviceSecrets(this).save(server,token)
                    if (UsageCollector.hasPermission(this)) DeviceSecrets(this).startObserving()
                    respond(reply,id,nativeStatus())
                }
                "sync" -> lifecycleScope.launch {
                    try {
                        check(onDevice || DeviceSecrets(this@FullAppActivity).baseUrl() == server) { "Connect this phone to the current server first." }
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
                    require(ServerPolicy.exportFilename(filename)) { "Invalid export filename." }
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
    private fun settleUp(agreementId:String,id:String,reply:AppReply) {
        require(agreementId.matches(Regex("[A-Za-z0-9_-]{1,160}"))) { "Choose a current agreement." }
        lifecycleScope.launch {
            try {
                val value=withContext(Dispatchers.IO) { LocalWorkspace(this@FullAppActivity).device("/device/settlement",JSONObject().put("agreement_id",agreementId)) }
                val upi=value.optString("upi_id");val amount=value.optLong("amount_rupees",0)
                require(upi.matches(Regex("[A-Za-z0-9._-]{2,100}@[A-Za-z0-9.-]{2,80}")) && amount in 1..1000000) { "Check your friend's UPI ID and the amount in the agreement." }
                val name=value.optString("recipient_name","Your friend").take(80)
                AlertDialog.Builder(this@FullAppActivity).setTitle("Open your UPI app?")
                    .setMessage("Payee: "+name+"\nUPI ID: "+upi+"\nAmount: INR "+amount+"\n\nReview the payee again in your payment app. Gritfit does not verify payment or transfer money automatically.")
                    .setNegativeButton("Cancel") { _,_ -> respond(reply,id,JSONObject().put("opened",false)) }
                    .setPositiveButton("Review in UPI app") { _,_ ->
                        val uri=Uri.Builder().scheme("upi").authority("pay").appendQueryParameter("pa",upi).appendQueryParameter("pn",name)
                            .appendQueryParameter("am",amount.toString()).appendQueryParameter("cu","INR").appendQueryParameter("tn","Gritfit agreement").build()
                        try { startActivity(Intent.createChooser(Intent(Intent.ACTION_VIEW,uri),"Choose payment app"));respond(reply,id,JSONObject().put("opened",true).put("verified",false)) }
                        catch(_:Exception) { respond(reply,id,null,"No UPI app is available. Your ledger has not changed.") }
                    }.setOnCancelListener { respond(reply,id,JSONObject().put("opened",false)) }.show()
            } catch(e:Exception) { if(e is CancellationException)throw e;respond(reply,id,null,e.message ?: "Settlement is unavailable.") }
        }
    }

    override fun onPause() { gnaniAssistant.cancel();gnaniAssistant.stopListening(false);gnaniAssistant.stopSpeaking();coachVoice.stop();coachVoice.stopSpeaking();web?.onPause(); CookieManager.getInstance().flush(); super.onPause() }
    override fun onDestroy() {
        coachActivationDialog?.dismiss();coachActivationDialog=null
        localPort?.close(); localPort = null
        mediaPermission?.deny(); filePicker?.onReceiveValue(null)
        gnaniAssistant.close();coachVoice.close();captureRequest=null;speechPermissionReply=null
        web?.apply { stopLoading(); destroy() }; web = null; super.onDestroy()
    }
}
