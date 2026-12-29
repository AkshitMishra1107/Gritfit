package `in`.gritfit.companion

import android.os.Build
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic install fixture in a disposable emulator; no enrollment or provider requests. */
@RunWith(AndroidJUnit4::class)
class ManagedCoachSecretsInstrumentedTest {
    @Test fun managedActivationNeverFallsBackToSavedPersonalKeyAndForgetKeepsReservations() {
        assumeTrue(Build.HARDWARE in setOf("ranchu","goldfish"))
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        val prefs=context.getSharedPreferences("gritfit_gnani_private",0)
        prefs.edit().clear().commit()
        val personal=GnaniSecrets(context,"")
        val managed=GnaniSecrets(context,"https://gritfit-coach.test-account.workers.dev")
        val token="a".repeat(43)
        try {
            personal.save("synthetic-personal-fixture",true,true,true,true,120)
            assertTrue(personal.configured());assertFalse(managed.configured())
            managed.activate(token,System.currentTimeMillis()+60000,true,managed.revision())
            assertTrue(managed.configured());assertTrue(managed.speechAvailable());assertFalse(personal.configured())
            assertEquals(token,managed.credential())
            assertFalse(prefs.all.values.any { it.toString().contains(token) })
            assertFalse(managed.status().toString().contains(token))
            assertFalse(managed.status().optBoolean("key_present"))
            assertFalse(managed.status().optBoolean("free_allocation_confirmed"))
            assertFalse(managed.status().optBoolean("live_verified"))
            assertEquals(10,managed.status().getJSONObject("caps").getInt("daily_requests"))
            assertThrows(IllegalArgumentException::class.java) { managed.saveManaged(true,true,true,11) }
            assertTrue("An invalid cap must not change activation or consent.",managed.configured())
            managed.reserve(inputChars=100,outputTokens=384)
            managed.saveManaged(true,false,false,10)
            assertFalse(managed.enabled());assertFalse(managed.configured())
            assertFalse(managed.status().getBoolean("context_consent"))
            managed.activate(token,System.currentTimeMillis()+60000,true,managed.revision())
            managed.block(401)
            assertFalse(managed.configured());assertEquals("",managed.credential())
            assertFalse(prefs.contains("device_credential"))
            assertEquals(1,managed.status().getJSONObject("usage").getInt("requests"))
            managed.activate(token,System.currentTimeMillis()+60000,false,managed.revision())
            assertTrue(managed.configured());assertFalse(managed.speechAvailable())
            prefs.edit().putLong("device_expires",System.currentTimeMillis()-1).commit()
            assertFalse(managed.configured());assertEquals("",managed.credential())
            managed.forget()
            assertFalse(managed.status().getBoolean("context_consent"))
            assertFalse(managed.status().getBoolean("cloud_stt_enabled"))
            assertFalse(prefs.contains("device_origin"));assertFalse(prefs.contains("credential"))
            assertEquals(1,managed.status().getJSONObject("usage").getInt("requests"))
        } finally { managed.forget();prefs.edit().clear().commit() }
    }
}
