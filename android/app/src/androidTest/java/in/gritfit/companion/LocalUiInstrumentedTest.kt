package `in`.gritfit.companion

import android.content.Intent
import android.app.Activity
import android.os.Build
import android.os.SystemClock
import android.view.View
import android.view.ViewGroup
import android.webkit.WebView
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.runner.lifecycle.ActivityLifecycleMonitorRegistry
import androidx.test.runner.lifecycle.Stage
import androidx.work.WorkManager
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.TimeUnit
import java.util.UUID
import java.util.concurrent.atomic.AtomicBoolean

/** Fresh UI fixture on a disposable emulator; existing encrypted records are staged and restored.
 * No Gnani preference/key/reservation clearing or Android permission/SMS requests.
 */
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
        val existingActivity=AtomicBoolean(false)
        runner.runOnMainSync {
            existingActivity.set(listOf(Stage.CREATED,Stage.STARTED,Stage.RESUMED,Stage.PAUSED,Stage.STOPPED)
                .any { ActivityLifecycleMonitorRegistry.getInstance().getActivitiesInStage(it).isNotEmpty() })
        }
        assertTrue("Close existing app activities before moving the UI fixture's encrypted files.",!existingActivity.get())
        assertTrue("Disable cloud coaching before the offline UI fixture; no provider request is permitted.",!GnaniSecrets(context).configured())
        val background=context.getSharedPreferences("gritfit_worker",0)
        assertTrue("UI isolation requires disabled background sync and reminders.",
            !background.getBoolean("enabled",false) && !background.getBoolean("reminders_enabled",false))
        assertTrue("UI isolation requires disabled SMS transport.",!context.getSharedPreferences("gritfit_sms",0).getBoolean("enabled",false))
        val work=WorkManager.getInstance(context)
        for(name in listOf("gritfit_usage","gritfit_reminders","gritfit_reminders_now","gritfit_sms","gritfit_sms_now","gritfit_sms_due","gritfit_schedule_rebuild"))
            assertTrue("Finish or cancel existing background work before isolated UI testing: $name",
                work.getWorkInfosForUniqueWork(name).get(5,TimeUnit.SECONDS).none { !it.state.isFinished })
        val names=listOf("workspace.bin","workspace.bin.bak","workspace.bin.new")
        val staging=File(context.filesDir,"ui-smoke-preserved-${UUID.randomUUID()}")
        assertTrue("Could not create the private preservation directory.",staging.mkdir())
        // Match the engine's lock: do not move/restore a file in the middle of an AtomicFile write.
        val lock=LocalWorkspace::class.java.getDeclaredField("lock").apply { isAccessible=true }.get(null)
        val preserved=mutableListOf<String>()
        try {
            synchronized(lock) {
                for(name in names) {
                    val original=File(context.filesDir,name)
                    if(original.exists()) {
                        check(original.renameTo(File(staging,name))) { "Could not preserve encrypted workspace file: $name" }
                        preserved.add(name)
                    }
                }
            }
        } catch(error:Throwable) {
            synchronized(lock) {
                for(name in preserved)check(File(staging,name).renameTo(File(context.filesDir,name))) { "Encrypted original remains preserved in ${staging.name}/$name" }
            }
            staging.delete()
            throw error
        }
        var screen:Activity?=null
        fun js(script:String):String {
            val result=ArrayBlockingQueue<String>(1)
            runner.runOnMainSync {
                screen?.let { findWeb(it.window.decorView)?.evaluateJavascript(script) { value -> result.offer(value ?: "null") } }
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
            screen = runner.startActivitySync(Intent(context,FullAppActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            expect("document.querySelector('#g8-profile') && window.GritfitNative.available()")
            js("document.querySelector('#g8-profile [name=name]').value='Emulator';document.querySelector('#g8-profile button').click()")
            expect("document.querySelector('[data-act=routine]')")
            js("document.querySelector('[data-act=routine]').click()")
            expect("document.querySelector('#g8-routine')")
            js("document.querySelector('#g8-routine [name=name]').value='Evening movement';document.querySelector('#g8-routine [name=goal]').value='Move more';document.querySelector('#g8-routine [name=reminders]').checked=false;document.querySelector('#g8-routine .primary').click()")
            expect("document.querySelector('[data-act=confirm-callback]')")
            js("document.querySelector('[data-act=confirm-callback]').click()")
            // The background Today view renders as soon as the routine is saved, while
            // first-use settings/draft writes may still keep the confirmation open.
            // Wait for the completed flow before sending the next navigation action.
            expect("!document.querySelector('#g8-layer .g8-sheet') && document.querySelector('.g8-nav [data-id=today][aria-current=page]') && document.querySelector('.g8-coach-scene')")
            expect("document.querySelectorAll('.g8-date-scroll button').length===7")
            assertTrue("All four primary tabs must be present",js("Array.from(document.querySelectorAll('.g8-nav [data-id]')).map(n=>n.dataset.id).join(',')==='today,plan,progress,you'")=="true")
            assertTrue(js("document.documentElement.scrollWidth<=innerWidth+1")=="true")
            js("document.querySelector('.g8-nav [data-id=plan]').click()")
            expect("document.querySelector('.g8-nav [data-id=plan][aria-current=page]') && document.querySelector('.g8-routine') && document.body.innerText.includes('Evening movement')")
            js("document.querySelector('.g8-nav [data-id=progress]').click()")
            expect("document.querySelector('.g8-month')")
            js("document.querySelector('.g8-nav [data-id=you]').click()")
            expect("document.querySelector('#g8-settings') && document.querySelector('#g8-readiness')")
            js("document.querySelector('.g8-nav [data-id=today]').click()")
            expect("document.querySelector('.g8-coach-scene[data-act=coach-full]')")
            // Keep the genuine offline native query path, but suppress the optional managed
            // activation offer in this UI fixture. Never provision or consume cloud requests.
            js("""window.qaBaseNative=window.GritfitNative;window.qaActivationCalls=0;
                window.GritfitNative={available:window.qaBaseNative.available,request:function(action,values){
                    if(action==='gnani_activate'){window.qaActivationCalls++;return Promise.resolve({activated:false});}
                    if(action==='gnani_status')return window.qaBaseNative.request(action,values).then(function(status){return Object.assign({},status,{managed_available:false});});
                    return window.qaBaseNative.request(action,values);
                }};document.querySelector('.g8-coach-scene').click();""")
            expect("document.querySelector('.g8-coach.expanded #g8-chat')")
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
            js("window.qaConversation=document.querySelector('#g8-coach-log').innerText;document.querySelector('#g8-chat-input').value='Keep this unsent question';document.querySelector('[data-act=coach-expand]').click()")
            expect("document.querySelector('.g8-coach:not(.expanded)') && document.querySelector('#g8-chat-input').value==='Keep this unsent question'")
            js("document.querySelector('[data-act=coach-expand]').click()")
            expect("document.querySelector('.g8-coach.expanded') && document.querySelector('#g8-coach-log').innerText===window.qaConversation && document.querySelector('#g8-chat-input').value==='Keep this unsent question'")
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
            assertTrue(screen?.isFinishing==false)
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
            assertTrue("The UI fixture must not activate a cloud service",js("window.qaActivationCalls===0")=="true")
            assertTrue("Cloud coaching must remain unconfigured",!GnaniSecrets(context).configured())
        } finally {
            runner.runOnMainSync { screen?.finish() }
            runner.waitForIdleSync()
            synchronized(lock) {
                // Only the synthetic active workspace is removed. Preserved encrypted bytes
                // stay in the app-private staging directory until each rename succeeds.
                for(name in names) {
                    val fixture=File(context.filesDir,name)
                    check(!fixture.exists() || fixture.delete()) { "Could not clear synthetic workspace; encrypted original remains in ${staging.name}" }
                }
                for(name in preserved)check(File(staging,name).renameTo(File(context.filesDir,name))) { "Encrypted original remains preserved in ${staging.name}/$name" }
                check(staging.delete()) { "Private workspace preservation directory could not be removed." }
            }
        }
    }
}
