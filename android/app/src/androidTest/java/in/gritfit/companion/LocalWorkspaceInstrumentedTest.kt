package `in`.gritfit.companion

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.chaquo.python.Python
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.time.Instant
import java.util.UUID

@RunWith(AndroidJUnit4::class)
class LocalWorkspaceInstrumentedTest {
    private val context get() = InstrumentationRegistry.getInstrumentation().targetContext

    @Test fun packagedPythonTimezonesAndSessionRulesWorkWithoutServer() {
        var clock = Instant.parse("2027-01-04T12:00:00Z")
        val filename = "smoke_${UUID.randomUUID()}.bin"
        val workspace = LocalWorkspace(context,{clock},filename)
        fun call(path: String, body: JSONObject? = null): JSONObject {
            val result = workspace.request(path,if (body == null) "GET" else "POST",body)
            assertTrue(result.toString(),result.getInt("status") in 200..299)
            return result.getJSONObject("body")
        }
        try {
            call("/auth/local",JSONObject().put("name","APK private smoke profile"))
            val py = Python.getInstance()
            // Calls from Kotlin have no Python caller frame. Supply globals explicitly.
            val globals = py.builtins.callAttr("dict")
            assertEquals(19800.0,py.builtins.callAttr("eval","__import__('zoneinfo').ZoneInfo('Asia/Kolkata').utcoffset(__import__('datetime').datetime(2027,1,1)).total_seconds()",globals).toDouble(),0.0)
            assertEquals(128,py.builtins.callAttr("eval","__import__('hashlib').scrypt(b'test',salt=b'static-smoke-salt',n=16384,r=8,p=1).hex()",globals).toString().length)
            call("/commitment",JSONObject().put("goal","Move every day").put("reason","I want more energy for the things I enjoy.")
                .put("days",JSONArray(listOf(0,1,2,3,4,5,6))).put("time","12:00").put("end_time","12:05").put("timezone","UTC")
                .put("activity","gym").put("duration_minutes",5).put("stake",100).put("voice_consent",true).put("usage_consent",false))
            val window = call("/state").getJSONObject("state").getJSONArray("windows").getJSONObject(0)
            val id = window.getString("id")
            for(phase in listOf("start","end")) {
                clock=clock.plusSeconds(1)
                val result=workspace.request("/device/photo-assessment","POST",JSONObject().put("window_id",id)
                    .put("activity","gym").put("phase",phase).put("status","context_match")
                    .put("receipt_id",UUID.randomUUID().toString()).put("assessment",JSONObject().put("engine","instrumented_fixture").put("photos_retained",false)),true)
                assertEquals(result.toString(),200,result.getInt("status"))
            }
            val finished=call("/state").getJSONObject("state").getJSONArray("windows").getJSONObject(0)
            assertEquals("completed",finished.getString("state"))
            assertEquals("NOT_APPLICABLE",finished.getString("stake_status"))
            val export = call("/export")
            assertTrue(export.toString().contains("Move every day"))
            val reopened = LocalWorkspace(context,{clock},filename).request("/state").getJSONObject("body")
            assertEquals("APK private smoke profile",reopened.getJSONObject("state").getString("name"))
            val ciphertext = File(context.filesDir,filename).readBytes()
            assertFalse(String(ciphertext,Charsets.ISO_8859_1).contains("APK private smoke profile"))
            assertThrows(IllegalArgumentException::class.java) {
                workspace.request(JSONObject().put("path","/device/sync").put("method","POST").put("native",true))
            }
        } finally { File(context.filesDir,filename).delete(); File(context.filesDir,"$filename.bak").delete() }
    }

    @Test fun damagedEncryptedWorkspaceIsNeverSilentlyReset() {
        val filename = "damaged_${UUID.randomUUID()}.bin"
        val workspace = LocalWorkspace(context,filename=filename)
        val file = File(context.filesDir,filename)
        try {
            val created = workspace.request("/auth/local","POST",JSONObject().put("name","Encrypted profile"))
            assertEquals(200,created.getInt("status"))
            val damaged = file.readBytes().also { it[it.lastIndex] = (it.last().toInt() xor 1).toByte() }
            file.writeBytes(damaged)
            assertThrows(IllegalStateException::class.java) { workspace.request("/state") }
            assertArrayEquals(damaged,file.readBytes())
        } finally { file.delete(); File(context.filesDir,"$filename.bak").delete() }
    }
}
