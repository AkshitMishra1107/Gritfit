package `in`.gritfit.companion

object SmsReplyPolicy {
    fun command(text:String):String? = text.trim().uppercase().takeIf { it.matches(Regex("GFIT (JOIN|CLOSE|STOP|DONE) [0-9A-F]{6}")) }
    fun samePhone(left:String,right:String):Boolean {
        fun digits(value:String)=value.filter { it.isDigit() }.removePrefix("00")
        val first=digits(left);val second=digits(right)
        return first.length in 8..15 && first==second
    }
}
