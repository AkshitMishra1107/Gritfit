package `in`.gritfit.companion

import android.content.Context
import android.content.ContextWrapper
import android.content.SharedPreferences
import android.os.Build
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.time.LocalDate
import java.time.ZoneOffset
import java.util.UUID
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference

/** Real native/Python pipeline with an injected fake transport only. No real credential or network. */
@RunWith(AndroidJUnit4::class)
class GnaniAssistantInstrumentedTest {
    @Test(timeout = 90_000)
    fun syntheticChatCommitsThroughLocalEngineWithoutMarkingFakeTransportLive() {
        assumeTrue("Disposable Android emulator required.", Build.HARDWARE in setOf("ranchu", "goldfish"))
        val runner = InstrumentationRegistry.getInstrumentation()
        val target = runner.targetContext
        val suffix = UUID.randomUUID().toString()
        val preferenceName = "gnani_fake_pipeline_$suffix"
        val directory = File(target.cacheDir, "gnani_fake_pipeline_$suffix")
        assertTrue("Could not create isolated fixture workspace.", directory.mkdir())
        val context = object : ContextWrapper(target) {
            override fun getApplicationContext(): Context = this
            override fun getFilesDir(): File = directory
            override fun getSharedPreferences(name: String, mode: Int): SharedPreferences =
                target.getSharedPreferences(if (name == "gritfit_gnani_private") preferenceName else name, mode)
        }
        val calls = AtomicInteger(0)
        val phase = AtomicReference("not_started")
        val expectedReply = "Synthetic kind recovery advice."
        // Deliberately generated per run and usable only by the fake transport below.
        val fixtureKey = "gritfit-no-network-fixture-$suffix"
        val fakeHttp = GnaniHttp(GnaniTransport { request, call ->
            phase.set("fake_transport")
            calls.incrementAndGet()
            call.checkActive()
            assertTrue("Only one fake chat request is allowed.", calls.get() == 1 && request.path == GnaniPolicy.CHAT_PATH)
            assertTrue("Isolated fixture credential must reach only the injected fake transport.", request.key == fixtureKey)
            assertTrue("Native request must use bounded chat JSON.", request.contentType == "application/json" && request.bytes.size in 1..65536)
            val sent = JSONObject(String(request.bytes, Charsets.UTF_8))
            assertTrue("Native request must use the expected model and bounded output.",
                sent.getString("model") == "evon-v3.5" && sent.getInt("max_tokens") == GnaniPolicy.OUTPUT_TOKENS && !sent.getBoolean("stream"))
            val answer = JSONObject().put("reply", expectedReply).put("proposal", JSONObject.NULL)
            val response = JSONObject().put("choices", JSONArray().put(JSONObject().put("message", JSONObject().put("content", answer.toString()))))
            GnaniHttpResponse(200, "application/json", response.toString().toByteArray(Charsets.UTF_8))
        })
        val secrets = GnaniSecrets(context)
        val assistant = GnaniAssistant(context, { event ->
            if (event.optString("source") == "coach") when (event.optString("status")) {
                "thinking" -> phase.set("thinking")
                "delta" -> phase.set("native_delta")
                "error" -> phase.set("native_error")
                "done" -> phase.set("native_done")
            }
        }, fakeHttp)
        var stage = "python_bootstrap"
        try {
            if (!Python.isStarted()) Python.start(AndroidPlatform(target.applicationContext))
            stage = "isolated_settings"
            secrets.save(fixtureKey, true, true, true, true, 3)
            assertTrue("Fixture must be configured in isolated preferences.", secrets.configured())
            assertTrue("Injected transport must never be marked as real network.", !fakeHttp.liveNetwork)
            val workspace = LocalWorkspace(context)
            stage = "synthetic_profile"
            local(workspace, "/auth/local", JSONObject().put("name", "Synthetic offline transport profile"))
            stage = "synthetic_routine"
            val tomorrow = LocalDate.now(ZoneOffset.UTC).plusDays(1)
            local(workspace, "/v8/routines", JSONObject().put("name", "Synthetic gentle walk")
                .put("goal", "A small comfortable activity").put("reason", "Synthetic fixture only")
                .put("timezone", "UTC").put("activity", "walk").put("mode", "personal")
                .put("verification", "photo").put("reminders", false)
                .put("slots", JSONArray().put(JSONObject().put("day", tomorrow.dayOfWeek.value - 1).put("start", "12:00").put("end", "12:10"))))
            val before = local(workspace, "/v8/state").getJSONObject("state")
            val projection = actionState(before)
            val sessionId = before.getJSONArray("sessions").getJSONObject(0).getString("id")
            stage = "native_query"
            val result = runBlocking { withTimeout(30_000) {
                assistant.query("I feel tired. Please offer kind synthetic recovery advice without changing my plan.", sessionId, "offline_pipeline_check")
            } }
            stage = "native_completion"
            assertTrue("Actual Assistant pipeline must commit one fake transport response.",
                result.getInt("status") == 200 && result.getJSONObject("body").optString("coach_mode") == "gnani" && calls.get() == 1)
            val after = local(workspace, "/v8/state").getJSONObject("state")
            val conversation = after.getJSONObject("conversation")
            val messages = conversation.getJSONArray("messages")
            val reply = messages.getJSONObject(messages.length() - 1)
            assertTrue("Actual native engine must retain the expected fake response.",
                reply.getString("text") == expectedReply && reply.getString("provider") == "gnani")
            assertTrue("Fake answer must not create a proposal or change activity state.",
                conversation.isNull("proposal") && actionState(after) == projection)
            assertTrue("Fake answer must not create delivery or financial records.",
                listOf("outbox", "ledger", "agreements").all { after.getJSONArray(it).length() == 0 })
            val status = secrets.status()
            assertTrue("Injected fake success must reserve usage without setting live verification.",
                !status.getBoolean("live_verified") && status.getJSONObject("usage").getInt("requests") == 1 &&
                    status.getJSONObject("usage").getInt("output_tokens_reserved") == GnaniPolicy.OUTPUT_TOKENS)
        } catch (error: Throwable) {
            if (error !is Exception && error !is AssertionError) throw error
            val reserved = runCatching { secrets.status().getJSONObject("usage").getInt("requests") }.getOrDefault(-1)
            // No messages, payloads or exception cause: the failure location/type is sufficient.
            throw AssertionError("Offline Gnani pipeline failed: stage=$stage; exception_type=${error.javaClass.simpleName}; " +
                "phase=${phase.get()}; fake_posts=${calls.get()}; reserved_requests=$reserved")
        } finally {
            try {
                runner.runOnMainSync { assistant.close() }
            } finally {
                try { secrets.forget() } finally {
                    target.deleteSharedPreferences(preferenceName)
                    directory.listFiles()?.forEach { it.delete() }
                    directory.delete()
                }
            }
        }
    }

    private fun local(workspace: LocalWorkspace, path: String, body: JSONObject? = null): JSONObject {
        val result = workspace.request(path, if (body == null) "GET" else "POST", body)
        val status = result.getInt("status")
        assertTrue("Synthetic local request $path must succeed (status=$status).", status in 200..299)
        return result.getJSONObject("body")
    }

    private fun actionState(state: JSONObject): String = JSONObject().also { projection ->
        for (name in listOf("routines", "sessions", "agreements", "ledger", "outbox", "rest", "preferences", "changes"))
            projection.put(name, state.opt(name))
    }.toString()
}
