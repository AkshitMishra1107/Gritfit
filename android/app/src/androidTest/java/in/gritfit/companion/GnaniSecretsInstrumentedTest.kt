package `in`.gritfit.companion

import android.os.Build
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Disposable emulator only. No real credential or network request. */
@RunWith(AndroidJUnit4::class)
class GnaniSecretsInstrumentedTest {
    @Test fun encryptedCredentialAndReservationsSurviveDisableAndReconnect() {
        assumeTrue(Build.HARDWARE in setOf("ranchu","goldfish"))
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        val prefs=context.getSharedPreferences("gritfit_gnani_private",0)
        prefs.edit().clear().commit()
        val store=GnaniSecrets(context,"")
        val fixture="gritfit-emulator-only-fixture-key"
        try {
            store.save(fixture,true,true,true,true,2)
            assertTrue(store.configured())
            assertEquals(fixture,GnaniSecrets(context,"").apiKey())
            assertFalse(prefs.all.values.any { it.toString().contains(fixture) })
            assertFalse(store.status().toString().contains(fixture))
            assertFalse(store.status().getBoolean("live_verified"))
            store.reserve(speechChars=80)
            store.forget()
            assertFalse(store.configured())
            assertEquals(1,store.status().getJSONObject("usage").getInt("requests"))
            store.save(fixture,true,true,true,true,2)
            store.reserve(inputChars=100,outputTokens=100)
            assertThrows(IllegalStateException::class.java){store.reserve(speechChars=1)}
            store.block(402)
            assertFalse(store.configured())
            assertEquals("payment_or_credits",store.status().getString("blocked_reason"))
        } finally {store.forget();prefs.edit().clear().commit()}
    }
}
