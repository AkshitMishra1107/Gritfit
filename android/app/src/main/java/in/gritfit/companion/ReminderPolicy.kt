package `in`.gritfit.companion

object ReminderPolicy {
    fun route(value: String) = if (value in setOf("home", "today", "coach", "schedule", "plan")) value else "coach"
    fun allowedHour(hour: Int) = hour in 8..20
    fun validId(value: String) = value.length in 1..160 && value.none { it.isISOControl() }
    fun shouldSchedule(id:String,at:Long,now:Long) = validId(id) && at>now
}
