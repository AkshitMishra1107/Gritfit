package `in`.gritfit.companion

object SmsPartsPolicy {
    const val MAX_PARTS=6
    // A later duplicate success must never erase a failed carrier callback.
    fun merge(previous:Boolean?,success:Boolean):Boolean = previous!=false && success
    fun aggregate(sent:List<Boolean?>,delivered:List<Boolean?>):String = when {
        sent.isEmpty() || sent.size!=delivered.size || sent.size>MAX_PARTS -> "unknown"
        sent.any { it==false } || delivered.any { it==false } -> "failed"
        delivered.all { it==true } -> "delivered"
        sent.all { it==true } -> "sent"
        else -> "unknown"
    }
}
