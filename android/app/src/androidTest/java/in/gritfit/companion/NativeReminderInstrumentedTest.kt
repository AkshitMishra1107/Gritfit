package `in`.gritfit.companion

import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.SystemClock
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Exercises Android identities without sending SMS, opening payment apps or firing alarms. */
@RunWith(AndroidJUnit4::class)
class NativeReminderInstrumentedTest {
    private val context get()=InstrumentationRegistry.getInstrumentation().targetContext

    @Test fun collidingHashesKeepDistinctAlarmAndSmsCallbacks() {
        assertEquals("Aa".hashCode(),"BB".hashCode())
        val alarmA=ScheduleAlarms.pending(context,"Aa")
        val alarmB=ScheduleAlarms.pending(context,"BB")
        val sentA=SmsDeliveryReceiver.callback(context,"Aa",0,2,false)
        val sentB=SmsDeliveryReceiver.callback(context,"BB",0,2,false)
        val secondPart=SmsDeliveryReceiver.callback(context,"Aa",1,2,false)
        val deliveredA=SmsDeliveryReceiver.callback(context,"Aa",0,2,true)
        try {
            assertNotEquals(alarmA,alarmB)
            assertNotEquals(sentA,sentB)
            assertNotEquals(sentA,secondPart)
            assertNotEquals(sentA,deliveredA)
        } finally { listOf(alarmA,alarmB,sentA,sentB,secondPart,deliveredA).forEach { it.cancel() } }
    }

    @Test fun collidingNotificationHashesNeverOverwriteAnotherReminder() {
        assumeTrue(Build.HARDWARE in setOf("ranchu","goldfish"))
        assumeTrue(ReminderNotifications.allowed(context))
        val manager=context.getSystemService(NotificationManager::class.java)
        try {
            assertTrue(ReminderNotifications.show(context,"Aa","Private","Private","today"))
            assertTrue(ReminderNotifications.show(context,"BB","Private","Private","today"))
            val deadline=SystemClock.elapsedRealtime()+3000
            while(SystemClock.elapsedRealtime()<deadline && !manager.activeNotifications.map { it.tag }.containsAll(setOf("Aa","BB"))) SystemClock.sleep(50)
            val tags=manager.activeNotifications.map { it.tag }.toSet()
            assertTrue(tags.containsAll(setOf("Aa","BB")))
            manager.activeNotifications.filter { it.tag in setOf("Aa","BB") }.forEach {
                assertEquals(android.app.Notification.VISIBILITY_PRIVATE,it.notification.visibility)
                assertFalse(it.notification.extras.getCharSequence(android.app.Notification.EXTRA_TEXT).toString().contains("Private"))
            }
        } finally { manager.cancel("Aa","Aa".hashCode());manager.cancel("BB","BB".hashCode()) }
    }

    @Test fun cancelledReadinessTestIgnoresAnAlreadyQueuedBroadcast() {
        assumeTrue(Build.HARDWARE in setOf("ranchu","goldfish"))
        assumeTrue(ReminderNotifications.allowed(context))
        val prefs=context.getSharedPreferences("gritfit_alarms",Context.MODE_PRIVATE)
        val manager=context.getSystemService(NotificationManager::class.java)
        try {
            ScheduleAlarms.test(context)
            assertTrue(prefs.getBoolean("test_pending",false))
            ScheduleAlarms.clear(context)
            assertFalse(prefs.getBoolean("test_pending",false))
            ScheduleAlarmReceiver().onReceive(context,Intent(context,ScheduleAlarmReceiver::class.java).putExtra("test",true))
            assertFalse(manager.activeNotifications.any { it.tag=="readiness-test" })
        } finally { ScheduleAlarms.clear(context);manager.cancel("readiness-test","readiness-test".hashCode()) }
    }
}
