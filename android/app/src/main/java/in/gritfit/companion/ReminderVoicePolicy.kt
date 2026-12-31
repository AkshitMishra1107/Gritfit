package `in`.gritfit.companion

/** Gender hints in Android voice IDs are optional; lack of a hint is not lack of a voice. */
object ReminderVoicePolicy {
    fun choose(ids:List<String>,preferred:String,gender:String):String? {
        ids.firstOrNull { it==preferred }?.let { return it }
        val stable=ids.sorted()
        return stable.firstOrNull {
            val lower=it.lowercase(java.util.Locale.ROOT)
            if(gender=="female")lower.contains("female") else lower.contains("male")&&!lower.contains("female")
        } ?: stable.firstOrNull()
    }
    fun maySpeak(unlocked:Boolean,normalRinger:Boolean,unrestrictedDnd:Boolean)=unlocked && normalRinger && unrestrictedDnd
}
