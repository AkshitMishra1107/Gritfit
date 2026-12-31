package `in`.gritfit.companion

import android.app.Activity
import android.content.Intent
import android.os.Build
import android.os.Handler
import android.os.Looper
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicBoolean

/** Actual static AudioTrack lifecycle with synthetic near-silent PCM only.
 * No Gnani request, microphone, SMS, credential change, or volume/mute adjustment.
 */
@RunWith(AndroidJUnit4::class)
class GnaniPlaybackInstrumentedTest {
    private val runner get()=InstrumentationRegistry.getInstrumentation()

    private fun foreground(test:(Activity)->Unit) {
        assumeTrue("Disposable Android 9+ emulator required.",
            Build.VERSION.SDK_INT>=28 && Build.HARDWARE in setOf("ranchu","goldfish"))
        assumeTrue("Bundled local workspace required.",WorkspaceMode.local(runner.targetContext))
        // A visible activity also satisfies foreground audio-focus requirements on newer Android.
        val screen=runner.startActivitySync(Intent(runner.targetContext,FullAppActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        try { test(screen) } finally { runner.runOnMainSync { screen.finish() } }
    }

    private fun synthetic(milliseconds:Int):GnaniAudio.Pcm {
        val bytes=ByteArray(24000*milliseconds/1000*2)
        // One least-significant PCM bit makes wiping observable without audible speech or music.
        for(index in bytes.indices step 2)bytes[index]=1
        return GnaniAudio.Pcm(bytes,24000,1)
    }

    @Test(timeout=15000)
    fun changedPrivacyGateStopsActivePlaybackAndWipesSamples()=foreground { screen ->
        val data=synthetic(2000)
        val allowed=AtomicBoolean(true)
        val finished=CountDownLatch(1)
        val started=AtomicInteger(0)
        var player:GnaniPlayback?=null
        try {
            runner.runOnMainSync {
                player=GnaniPlayback(screen) { event ->
                    if(event.optString("status")=="speaking")started.incrementAndGet()
                    if(event.optString("status")=="speech_done")finished.countDown()
                }
                checkNotNull(player).play(data){allowed.get()}
                // Represents locking or enabling DND, without changing either system setting.
                allowed.set(false)
            }
            assertEquals(1,started.get())
            assertTrue("A changed privacy gate must stop active playback.",finished.await(2,TimeUnit.SECONDS))
            assertTrue("Suppressed reminder PCM must be wiped.",data.samples.all { it.toInt()==0 })
        } finally { runner.runOnMainSync { player?.stop() };data.wipe() }
    }

    @Test(timeout=20000)
    fun staticBufferWritesBeforePlayingThenFinishesAndWipes()=foreground { screen ->
        val data=synthetic(800)
        val started=CountDownLatch(1)
        val finished=CountDownLatch(1)
        val levels=AtomicInteger(0)
        val completions=AtomicInteger(0)
        var player:GnaniPlayback?=null
        try {
            assertTrue("Fixture must contain nonzero samples before playback.",data.samples.any { it.toInt()!=0 })
            runner.runOnMainSync {
                player=GnaniPlayback(screen) { event ->
                    when(event.optString("status")) {
                        "speaking"->started.countDown()
                        "speech_level"->levels.incrementAndGet()
                        "speech_done"->{completions.incrementAndGet();finished.countDown()}
                    }
                }
                // Regresses checking STATE_INITIALIZED before the first MODE_STATIC write.
                checkNotNull(player).play(data)
            }
            assertTrue("Actual AudioTrack playback must start.",started.await(2,TimeUnit.SECONDS))
            assertTrue("Playback head must reach the actual static buffer end.",finished.await(8,TimeUnit.SECONDS))
            assertTrue("Playback must publish measured PCM levels while active.",levels.get()>0)
            assertEquals("One completion per buffer.",1,completions.get())
            assertTrue("Completed PCM must be wiped.",data.samples.all { it.toInt()==0 })
        } finally {
            runner.runOnMainSync { player?.stop() }
            data.wipe()
        }
    }

    @Test(timeout=15000)
    fun stopIsImmediateIdempotentAndSuppressesPendingLevelCallbacks()=foreground { screen ->
        val data=synthetic(2000)
        val started=AtomicInteger(0)
        val completions=AtomicInteger(0)
        val levels=AtomicInteger(0)
        var player:GnaniPlayback?=null
        try {
            runner.runOnMainSync {
                player=GnaniPlayback(screen) { event ->
                    when(event.optString("status")) {
                        "speaking"->started.incrementAndGet()
                        "speech_level"->levels.incrementAndGet()
                        "speech_done"->completions.incrementAndGet()
                    }
                }
                checkNotNull(player).play(data)
                player?.stop()
                player?.stop()
            }
            assertEquals(1,started.get())
            assertEquals("Repeated Stop must not manufacture extra completions.",1,completions.get())
            assertTrue("Stop must wipe PCM immediately.",data.samples.all { it.toInt()==0 })
            val barrier=CountDownLatch(1)
            Handler(Looper.getMainLooper()).postDelayed({barrier.countDown()},250)
            assertTrue(barrier.await(2,TimeUnit.SECONDS))
            assertEquals("Queued mouth-level callbacks must stop with playback.",0,levels.get())
        } finally {
            runner.runOnMainSync { player?.stop() }
            data.wipe()
        }
    }
}
