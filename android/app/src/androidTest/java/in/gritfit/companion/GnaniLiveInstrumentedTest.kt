package `in`.gritfit.companion

import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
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
import java.io.ByteArrayOutputStream
import java.io.File
import java.time.LocalDate
import java.time.ZoneOffset
import java.util.UUID
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Manual, disposable-emulator checks. Never include this class in a credential-fixture suite.
 * Configure the real key and all consents only in GnaniSettingsActivity, not in test arguments.
 * Run the live method by its exact method selector: it makes one chat, one TTS and one STT
 * request, with no retry, and retains the real local usage reservations even on failure.
 */
@RunWith(AndroidJUnit4::class)
class GnaniLiveInstrumentedTest {
    private val instrumentation get() = InstrumentationRegistry.getInstrumentation()

    private fun requireOptIn(argument: String) {
        assumeTrue("Explicit instrumentation opt-in required.",
            InstrumentationRegistry.getArguments().getString(argument) == "true")
        assumeTrue("Disposable Android emulator required.", Build.HARDWARE in setOf("ranchu", "goldfish"))
    }

    /** Opens only the existing native settings UI; the operator enters the key and consent. */
    @Test(timeout = 930_000)
    fun openNativeSettingsForManualSetup() {
        requireOptIn("gritfitSetupGnani")
        val context = instrumentation.targetContext
        val activity = instrumentation.startActivitySync(
            Intent(context, GnaniSettingsActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        try {
            val secrets = GnaniSecrets(context)
            val deadline = SystemClock.elapsedRealtime() + 900_000
            while (SystemClock.elapsedRealtime() < deadline) {
                if (secrets.configured() && secrets.speechAvailable()) {
                    report("setup_configured", true)
                    return
                }
                SystemClock.sleep(500)
            }
            assertTrue("Native Gnani setup was not completed within fifteen minutes.", false)
        } finally {
            instrumentation.runOnMainSync { activity.finish() }
        }
    }

    @Test(timeout = 360_000)
    fun syntheticRecoveryChatSpeechAndTranscriptionUseRealTransport() {
        requireOptIn("gritfitLiveGnani")
        val target = instrumentation.targetContext
        val secrets = GnaniSecrets(target)
        val initial = secrets.status()
        assumeTrue("Configure Gnani and consent through its native settings first.",
            secrets.configured() && secrets.speechAvailable() &&
                initial.optBoolean("context_consent") && initial.optBoolean("free_allocation_confirmed"))
        val initialRevision = secrets.revision()
        val initialUsage = initial.getJSONObject("usage")
        val caps = initial.getJSONObject("caps")
        // Preflight all three ceilings before spending any allowance. Never reset the counters.
        assumeTrue("Three requests and their maximum local budgets must remain available.",
            GnaniPolicy.fits(initialUsage.getInt("requests"), 3, caps.getInt("daily_requests")) &&
                GnaniPolicy.fits(initialUsage.getInt("input_chars"), GnaniPolicy.INPUT_CHARS, GnaniPolicy.DAILY_INPUT_CHARS) &&
                GnaniPolicy.fits(initialUsage.getInt("output_tokens_reserved"), GnaniPolicy.OUTPUT_TOKENS, GnaniPolicy.DAILY_OUTPUT_TOKENS) &&
                GnaniPolicy.fits(initialUsage.getInt("speech_chars"), GnaniPolicy.SPEECH_CHARS, GnaniPolicy.DAILY_SPEECH_CHARS) &&
                GnaniPolicy.fits(initialUsage.getInt("stt_seconds"), GnaniPolicy.RECORD_SECONDS, GnaniPolicy.DAILY_STT_SECONDS))

        val directory = File(target.cacheDir, "gnani_live_${UUID.randomUUID()}")
        assertTrue("Could not create isolated synthetic workspace.", directory.mkdir())
        // Only workspace files are isolated. SharedPreferences still delegate to the target app,
        // so GnaniSecrets reads the one credential already encrypted by the native settings UI.
        val context = object : ContextWrapper(target) {
            override fun getApplicationContext(): Context = this
            override fun getFilesDir(): File = directory
        }
        val speaking = AtomicBoolean(false)
        val speechFinished = CountDownLatch(1)
        val assistant = GnaniAssistant(context, { event ->
            // Deliberately retain only statuses, never event text or provider payloads.
            if (event.optString("source") == "tts") when (event.optString("status")) {
                "speaking" -> speaking.set(true)
                "speech_done" -> speechFinished.countDown()
            }
        })
        var stage = "synthetic_context_python_start"
        try {
            // Bootstrap Chaquopy against the real Application context. Its runtime assets and
            // extraction/cache paths belong to the app, while only workspace.bin is isolated.
            // A cold process must not bootstrap Python against the filesDir wrapper below.
            if (!Python.isStarted()) Python.start(AndroidPlatform(target.applicationContext))
            stage = "synthetic_context_workspace"
            val workspace = LocalWorkspace(context)
            stage = "synthetic_context_profile"
            local(workspace, "/auth/local", JSONObject().put("name", "Synthetic live integration profile"))
            val tomorrow = LocalDate.now(ZoneOffset.UTC).plusDays(1)
            stage = "synthetic_context_routine"
            local(workspace, "/v8/routines", JSONObject()
                .put("name", "Synthetic gentle walk").put("goal", "A small comfortable activity")
                .put("reason", "Synthetic test context only").put("timezone", "UTC")
                .put("activity", "walk").put("mode", "personal").put("verification", "photo")
                .put("reminders", false).put("slots", JSONArray().put(JSONObject()
                    .put("day", tomorrow.dayOfWeek.value - 1).put("start", "12:00").put("end", "12:10"))))
            stage = "synthetic_context_state"
            val before = local(workspace, "/v8/state").getJSONObject("state")
            stage = "synthetic_context_session_selection"
            assertTrue("Synthetic routine must create a selectable session.", before.optJSONArray("sessions")?.length()?.let { it > 0 } == true)
            val sessionId = before.getJSONArray("sessions").getJSONObject(0).getString("id")
            stage = "synthetic_context_safety_snapshot"
            val unchanged = actionState(before)
            assertTrue("Synthetic context must have no delivery or financial setup.", noExternalEffects(before))
            report("synthetic_context_ready", true)

            stage = "chat"
            val query = runBlocking { withTimeout(75_000) {
                assistant.query("I feel tired and missed a synthetic exercise session. What is a kind recovery step? " +
                    "Please offer gentle advice only; do not change my plan.", sessionId, "synthetic_live_check")
            } }
            val body = query.getJSONObject("body")
            assertTrue("Live chat must complete without offline fallback.",
                query.getInt("status") == 200 && body.optString("coach_mode") == "gnani")
            val messages = body.getJSONObject("state").getJSONObject("conversation").getJSONArray("messages")
            val reply = messages.getJSONObject(messages.length() - 1)
            assertTrue("Native engine must retain a Gnani coach reply.", reply.optString("provider") == "gnani")
            val text = reply.getString("text")
            assertTrue("Native chat reply must be speakable.", text.length in 1..GnaniPolicy.SPEECH_CHARS)
            assertTrue("Live chat must mark the existing settings as verified.", secrets.status().getBoolean("live_verified"))
            assertTrue("Chat must reserve one request and its text budgets.",
                usage(secrets, "requests") == initialUsage.getInt("requests") + 1 &&
                    usage(secrets, "input_chars") > initialUsage.getInt("input_chars") &&
                    usage(secrets, "output_tokens_reserved") == initialUsage.getInt("output_tokens_reserved") + GnaniPolicy.OUTPUT_TOKENS)
            report("chat_live_verified", true)

            stage = "tts"
            val speechReady = CountDownLatch(1)
            val speechSucceeded = AtomicBoolean(false)
            instrumentation.runOnMainSync {
                assistant.speak(text, "male", "warm") { result, error ->
                    speechSucceeded.set(error == null && result != null &&
                        result.optString("provider") == "gnani" && !result.optBoolean("offline", true))
                    speechReady.countDown()
                }
            }
            assertTrue("Native live TTS must prepare successfully.", speechReady.await(60, TimeUnit.SECONDS) && speechSucceeded.get())
            assertTrue("Native playback must start and finish.",
                speechFinished.await(125, TimeUnit.SECONDS) && speaking.get())
            assertTrue("TTS must reserve one request and speech characters.",
                usage(secrets, "requests") == initialUsage.getInt("requests") + 2 &&
                    usage(secrets, "speech_chars") == initialUsage.getInt("speech_chars") + SpokenValues.normalize(text).length)
            report("tts_native_playback_completed", true)

            stage = "stt"
            assertTrue("Native consent must remain enabled before synthetic STT.",
                secrets.revision() == initialRevision && secrets.speechAvailable())
            syntheticStt(secrets)
            assertTrue("Exactly three local request reservations are required.",
                usage(secrets, "requests") == initialUsage.getInt("requests") + 3 &&
                    usage(secrets, "stt_seconds") == initialUsage.getInt("stt_seconds") + 8)
            report("stt_live_transcript_nonempty", true)

            stage = "confirmation_guard"
            val rejected = workspace.request("/v8/coach/confirm", "POST", JSONObject().put("proposal_id", "never-confirmed"))
            assertTrue("An unmatched confirmation must be rejected locally.", rejected.getInt("status") in 400..499)
            val after = local(workspace, "/v8/state").getJSONObject("state")
            assertTrue("Advice must not change activities without valid local confirmation.", unchanged == actionState(after))
            assertTrue("No SMS, payment, ledger or agreement may be produced.", noExternalEffects(after))
            assertTrue("Settings must remain verified with unchanged consent.",
                secrets.revision() == initialRevision && secrets.status().getBoolean("live_verified"))
            report("budgets_and_no_unconfirmed_changes", true)
        } catch (error: Exception) {
            // Do not let transport exceptions or JSON diagnostics expose provider bodies.
            // Fixture-only diagnostics expose a class and known flags, never exception text,
            // response bodies, saved settings, provider replies or a chained exception cause.
            val diagnostic = if (stage.startsWith("synthetic_context_"))
                "; exception_type=${error.javaClass.simpleName}; python_started=${Python.isStarted()}; isolated_directory_exists=${directory.isDirectory}"
                else ""
            throw AssertionError("Live Gnani check failed at stage: $stage$diagnostic; no automatic retry was made.")
        } finally {
            try {
                instrumentation.runOnMainSync { assistant.close() }
            } finally {
                try {
                    // Disposable-emulator lifecycle only: remove the native credential/consent,
                    // retaining all real usage reservations. This does not revoke a server key.
                    secrets.forget()
                } finally {
                    // The directory is freshly created above and contains only this test's workspace.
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

    private fun usage(secrets: GnaniSecrets, name: String) = secrets.status().getJSONObject("usage").getInt(name)

    private fun actionState(state: JSONObject): String = JSONObject().also { snapshot ->
        for (name in listOf("routines", "sessions", "agreements", "ledger", "outbox", "rest", "preferences", "changes"))
            snapshot.put(name, state.opt(name))
    }.toString()

    private fun noExternalEffects(state: JSONObject) =
        listOf("outbox", "ledger", "agreements").all { state.getJSONArray(it).length() == 0 }

    /** Recorder has no buffer injection API. Exercise its actual HTTP endpoint using synthetic
     * speech only, converted in memory to the recorder's 16 kHz mono PCM format. No microphone. */
    private fun syntheticStt(secrets: GnaniSecrets) {
        val source = instrumentation.context.assets.open("gnani-live-synthetic.wav").use { it.readBytes() }
        var wav: ByteArray? = null
        var multipart: ByteArray? = null
        try {
            val pcm = GnaniAudio.wav(source)
            try {
                assertTrue("The synthetic asset must be an eight second mono recording.",
                    pcm.channels == 1 && pcm.frames == pcm.sampleRate * 8)
                val samples = ByteArray(16000 * 2 * 8)
                try {
                    for (frame in 0 until samples.size / 2) {
                        val input = (frame.toLong() * pcm.sampleRate / 16000).toInt() * 2
                        samples[frame * 2] = pcm.samples[input]
                        samples[frame * 2 + 1] = pcm.samples[input + 1]
                    }
                    wav = GnaniAudio.wavHeader(samples)
                } finally { samples.fill(0) }
            } finally { pcm.wipe() }
            val boundary = "gritfit-live-synthetic-" + UUID.randomUUID()
            val output = ByteArrayOutputStream()
            fun part(name: String, value: String) {
                output.write(("--$boundary\r\nContent-Disposition: form-data; name=\"$name\"\r\n\r\n$value\r\n").toByteArray(Charsets.UTF_8))
            }
            part("model", "prisma-v3.0")
            part("language_code", "en-IN")
            output.write(("--$boundary\r\nContent-Disposition: form-data; name=\"audio_file\"; filename=\"synthetic.wav\"\r\nContent-Type: audio/wav\r\n\r\n").toByteArray(Charsets.UTF_8))
            output.write(requireNotNull(wav))
            output.write(("\r\n--$boundary--\r\n").toByteArray(Charsets.US_ASCII))
            multipart = output.toByteArray()
            secrets.reserve(sttSeconds = 8)
            val revision = secrets.revision()
            val response = GnaniHttp().post(GnaniPolicy.STT_PATH, secrets.apiKey(),
                "multipart/form-data; boundary=$boundary", requireNotNull(multipart), 32768, GnaniCall())
            try {
                if (GnaniPolicy.blocks(response.status)) secrets.block(response.status)
                assertTrue("Synthetic live STT must return success.", response.status in 200..299)
                assertTrue("Consent must remain current after STT.",
                    secrets.revision() == revision && secrets.speechAvailable())
                val result = JSONObject(String(response.bytes, Charsets.UTF_8))
                assertTrue("Synthetic live STT must return a nonempty transcript.",
                    result.optBoolean("success", true) && result.optString("transcript").isNotBlank())
                secrets.verified()
            } finally { response.bytes.fill(0) }
        } finally {
            source.fill(0)
            wav?.fill(0)
            multipart?.fill(0)
        }
    }

    private fun report(name: String, value: Boolean) {
        instrumentation.sendStatus(0, Bundle().apply { putBoolean("gnani_$name", value) })
    }
}
