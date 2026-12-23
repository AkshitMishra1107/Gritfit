package `in`.gritfit.companion

import android.content.Intent
import android.os.Build
import android.os.SystemClock
import android.view.View
import android.view.ViewGroup
import android.webkit.WebView
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.TimeUnit

/** Full onboarding smoke test on a fresh emulator. No permissions or SMS are requested. */
@RunWith(AndroidJUnit4::class)
class LocalUiInstrumentedTest {
    private fun findWeb(view:View):WebView? {
        if (view is WebView) return view
        if (view is ViewGroup) for (i in 0 until view.childCount) {
            findWeb(view.getChildAt(i))?.let { return it }
        }
        return null
    }
    @Test fun startOnPhoneAndOpenCoach() {
        val runner = InstrumentationRegistry.getInstrumentation()
        val context = runner.targetContext
        assumeTrue(Build.HARDWARE in setOf("ranchu","goldfish") && WorkspaceMode.local(context))
        assumeTrue(!File(context.filesDir,"workspace.bin").exists())
        val screen = runner.startActivitySync(Intent(context,FullAppActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        fun js(script:String):String {
            val result=ArrayBlockingQueue<String>(1)
            runner.runOnMainSync {
                findWeb(screen.window.decorView)?.evaluateJavascript(script) { result.offer(it ?: "null") }
            }
            return result.poll(10,TimeUnit.SECONDS) ?: "no response"
        }
        fun expect(script:String) {
            val end=SystemClock.elapsedRealtime()+35000
            while (SystemClock.elapsedRealtime()<end) {
                if (js("Boolean($script)")=="true") return
                SystemClock.sleep(250)
            }
            throw AssertionError("UI step failed: $script. Screen: "+js("document.body.innerText.slice(0,450)"))
        }
        try {
            expect("document.querySelector('#gf-profile') && window.GritfitNative.available()")
            js("document.querySelector('[name=name]').value='Emulator';document.querySelector('#gf-profile button').click()")
            expect("document.querySelector('#gf-commitment')")
            js("document.querySelector('[data-name=pip]').click();document.querySelector('[data-action=setup-next]').click()")
            expect("document.querySelector('#gf-commitment').dataset.step==='1'")
            js("document.querySelector('[name=goal]').value='Move more';document.querySelector('[name=reason]').value='Feel more energetic each morning';for(let i=0;i<3;i++)document.querySelector('[data-action=setup-next]').click()")
            expect("document.querySelector('#gf-commitment').dataset.step==='4'")
            js("document.querySelector('#gf-commitment [type=submit]').click()")
            expect("document.querySelectorAll('.gf-date-strip button').length===5 && document.querySelector('[data-character=pip]')")
            assertTrue(js("document.documentElement.scrollWidth<=innerWidth+1")=="true")
            js("location.hash='progress'")
            expect("document.querySelector('.gf-heatmap')")
            js("location.hash='coach'")
            expect("document.querySelector('#gf-message')")
            js("document.querySelector('#gf-text').value='I am feeling low';document.querySelector('#gf-message button').click()")
            expect("document.querySelector('[data-action=coach-confirm]')")
            js("location.hash='you'")
            expect("document.querySelector('#gf-theme')")
            js("var theme=document.querySelector('#gf-theme');theme.value='dark';theme.dispatchEvent(new Event('change',{bubbles:true}))")
            expect("document.documentElement.dataset.gfTheme==='dark'")
        } finally { runner.runOnMainSync { screen.finish() } }
    }
}
