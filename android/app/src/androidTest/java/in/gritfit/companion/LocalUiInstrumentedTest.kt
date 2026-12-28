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
            expect("document.querySelector('#g8-profile') && window.GritfitNative.available()")
            js("document.querySelector('#g8-profile [name=name]').value='Emulator';document.querySelector('#g8-profile button').click()")
            expect("document.querySelector('[data-act=routine]')")
            js("document.querySelector('[data-act=routine]').click()")
            expect("document.querySelector('#g8-routine')")
            js("document.querySelector('#g8-routine [name=name]').value='Evening movement';document.querySelector('#g8-routine [name=goal]').value='Move more';document.querySelector('#g8-routine .primary').click()")
            expect("document.querySelector('[data-act=confirm-callback]')")
            js("document.querySelector('[data-act=confirm-callback]').click()")
            expect("document.querySelector('.g8-routine') && document.body.innerText.includes('Evening movement')")
            js("location.hash='today'")
            expect("document.querySelectorAll('.g8-date-scroll button').length===7")
            assertTrue(js("document.documentElement.scrollWidth<=innerWidth+1")=="true")
            js("location.hash='progress'")
            expect("document.querySelector('.g8-month')")
            js("location.hash='coach'")
            expect("document.querySelector('#g8-chat')")
            js("window.qaCoachRepliesBefore=document.querySelectorAll('#g8-coach-log .g8-bubble:not(.mine)[data-mid]').length;document.querySelector('#g8-chat-input').value='I am feeling low';document.querySelector('#g8-chat button').click()")
            expect("document.querySelector('#g8-coach-log').innerText.includes('I am feeling low')")
            // A user bubble and an enabled Send button also occur when the native turn fails.
            // Require a newly persisted, rendered coach bubble with actual reply text, excluding
            // the provider badge and pending/draft user text. Reply wording may change freely.
            expect("""(() => {
                const replies=Array.from(document.querySelectorAll('#g8-coach-log .g8-bubble:not(.mine)[data-mid]'));
                if(replies.length<=window.qaCoachRepliesBefore)return false;
                const reply=replies[replies.length-1],style=getComputedStyle(reply),rect=reply.getBoundingClientRect();
                return !reply.closest('[hidden]') && style.display!=='none' && style.visibility==='visible'
                    && style.opacity!=='0' && reply.getClientRects().length>0 && rect.width>0 && rect.height>0
                    && Array.from(reply.childNodes).some(node=>node.nodeType===Node.TEXT_NODE && node.textContent.trim().length>0);
            })()""")
            expect("!document.querySelector('#g8-chat button').disabled")
            // Hold one real rules response to exercise closing while a reply is
            // pending. No carrier or speech provider is involved in this fixture.
            js("""window.qaOriginalNative=window.GritfitNative;window.qaSpeakCount=0;window.qaSettled=false;
                window.GritfitNative={available:window.qaOriginalNative.available,request:function(action,values){
                    if(action==='speak'){window.qaSpeakCount++;}
                    if(action==='coach_query')return new Promise(function(resolve){
                        window.qaRelease=function(){window.qaOriginalNative.request(action,values).then(function(result){resolve(result);setTimeout(function(){window.qaSettled=true},50)})};
                    });
                    return window.qaOriginalNative.request(action,values);
                }};
                document.querySelector('#g8-chat-input').value='What is next?';document.querySelector('#g8-chat button').click();""")
            expect("typeof window.qaRelease==='function'")
            runner.runOnMainSync { (screen as FullAppActivity).onBackPressedDispatcher.onBackPressed() }
            expect("!document.querySelector('#g8-layer .g8-sheet')")
            assertTrue(!screen.isFinishing)
            js("window.qaRelease()")
            expect("window.qaSettled")
            assertTrue("A closed coach must not start delayed speech",js("window.qaSpeakCount===0")=="true")
            js("window.GritfitNative=window.qaOriginalNative")
            js("location.hash='you'")
            expect("document.querySelector('#g8-settings')")
            js("document.querySelector('#g8-settings [name=appearance]').value='dark';document.querySelector('#g8-settings [name=coach_character][value=pip]').checked=true;document.querySelector('#g8-settings .primary').click()")
            expect("document.documentElement.dataset.theme==='dark'")
            js("window.GritfitNative.request('api',{path:'/v8/state',method:'GET'}).then(r=>window.smokeState=r)")
            expect("window.smokeState && window.smokeState.body.state.schema_version===8 && window.smokeState.body.state.preferences.coach_character==='pip'")
        } finally { runner.runOnMainSync { screen.finish() } }
    }
}
