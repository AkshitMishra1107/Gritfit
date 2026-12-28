package `in`.gritfit.companion

import java.time.LocalDate
import java.time.LocalDateTime
import java.time.OffsetDateTime
import java.time.format.TextStyle
import java.util.Locale

/** Display values and speech values intentionally have different forms. */
object SpokenValues {
    fun number(value:Long):String {
        require(value in 0..999999999) { "Number is outside the supported range." }
        val small=listOf("zero","one","two","three","four","five","six","seven","eight","nine","ten","eleven","twelve","thirteen","fourteen","fifteen","sixteen","seventeen","eighteen","nineteen")
        val tens=listOf("","","twenty","thirty","forty","fifty","sixty","seventy","eighty","ninety")
        return when {
            value<20 -> small[value.toInt()]
            value<100 -> tens[(value/10).toInt()]+if(value%10==0L)"" else " "+number(value%10)
            value<1000 -> number(value/100)+" hundred"+if(value%100==0L)"" else " "+number(value%100)
            value<100000 -> number(value/1000)+" thousand"+if(value%1000==0L)"" else " "+number(value%1000)
            value<10000000 -> number(value/100000)+" lakh"+if(value%100000==0L)"" else " "+number(value%100000)
            else -> number(value/10000000)+" crore"+if(value%10000000==0L)"" else " "+number(value%10000000)
        }
    }
    fun time(hour:Int,minute:Int):String {
        require(hour in 0..23 && minute in 0..59)
        if(hour==0 && minute==0)return "midnight"
        if(hour==12 && minute==0)return "noon"
        val h=if(hour%12==0)12 else hour%12
        val part=when(hour){in 0..4->"at night";in 5..11->"in the morning";in 12..16->"in the afternoon";else->"in the evening"}
        return number(h.toLong())+when{minute==0->"";minute<10->" oh "+number(minute.toLong());else->" "+number(minute.toLong())}+" "+part
    }
    fun ordinal(value:Int):String {
        require(value in 1..31)
        val first=listOf("","first","second","third","fourth","fifth","sixth","seventh","eighth","ninth","tenth","eleventh","twelfth","thirteenth","fourteenth","fifteenth","sixteenth","seventeenth","eighteenth","nineteenth")
        return when { value<20->first[value];value==20->"twentieth";value<30->"twenty "+first[value-20];value==30->"thirtieth";else->"thirty first" }
    }
    fun date(value:LocalDate):String = value.dayOfWeek.getDisplayName(TextStyle.FULL,Locale.ENGLISH)+", the "+ordinal(value.dayOfMonth)+" of "+
        value.month.getDisplayName(TextStyle.FULL,Locale.ENGLISH)+", "+number(value.year.toLong())
    private fun range(first:String,last:String):String {
        val shared=listOf(" in the morning"," in the afternoon"," in the evening"," at night").firstOrNull { first.endsWith(it) && last.endsWith(it) }
        return (if(shared==null)first else first.removeSuffix(shared))+" to "+last
    }
    private fun hour12(hour:Int,period:String)=hour%12+if(period.lowercase(Locale.ROOT).startsWith("p"))12 else 0
    private fun numeric(value:String):Long? {
        if(!value.matches(Regex("(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,2}(?:,[0-9]{2})*,[0-9]{3})")))return null
        return value.replace(",","").toLongOrNull()?.takeIf { it in 0..999999999 }
    }
    private fun decimal(value:String):String? {
        val parts=value.split('.')
        val whole=numeric(parts[0]) ?: return null
        if(parts.size==1)return number(whole)
        if(parts.size!=2 || parts[1].length !in 1..3 || parts[1].any { !it.isDigit() })return null
        return number(whole)+" point "+parts[1].map { number((it-'0').toLong()) }.joinToString(" ")
    }
    fun validPronunciation(value:String)=value.matches(Regex("[\\p{L}\\p{M}][\\p{L}\\p{M} '\u2019-]{0,79}"))
    /** Only greetings: a name such as May must not rewrite a calendar month. */
    fun pronounceName(text:String,displayName:String,pronunciation:String):String {
        val name=displayName.trim();val spoken=pronunciation.trim()
        if(name.length !in 1..80 || name.any { it.isISOControl() } || !validPronunciation(spoken))return text
        val pattern=name.split(Regex("\\s+")).joinToString("\\s+") { Regex.escape(it) }
        return Regex("(\\b(?:hi|hello|hey|thanks|thank you|good morning|good afternoon|good evening|well done|great work)[, ]+)($pattern)(?=$|[\\s,!?.])",RegexOption.IGNORE_CASE)
            .replace(text) { it.groupValues[1]+spoken }
    }
    fun normalize(text:String):String {
        var result=Regex("(?<![\\p{L}\\p{N}])(-?)(?:₹|(?i:INR)\\s*)(-?)\\s*([0-9][0-9,]*)(?:\\.([0-9]{1,2}))?(?![0-9,]|\\.[0-9])").replace(text) { m ->
            val whole=numeric(m.groupValues[3]);val fraction=m.groupValues[4].padEnd(2,'0').toIntOrNull() ?: 0
            if(whole==null || (m.groupValues[1].isNotBlank() && m.groupValues[2].isNotBlank()))m.value else {
                val rupees=number(whole)+if(whole==1L)" rupee" else " rupees"
                val paise=number(fraction.toLong())+if(fraction==1)" paisa" else " paise"
                (if(m.groupValues[1].isNotBlank() || m.groupValues[2].isNotBlank())"minus " else "")+
                    when { fraction==0->rupees;whole==0L->paise;else->"$rupees and $paise" }
            }
        }
        result=normalizeDates(result)
        val separator="\\s*(?:[\\u2013\\u2014\\u2212\\uFFFD-]|\\bto\\b)\\s*"
        result=Regex("(?<![\\p{L}\\p{N}:])([1-9]|1[0-2])(?::([0-5][0-9]))?\\s*(?:(a\\.?m|p\\.?m)\\.?)?"+separator+"([1-9]|1[0-2])(?::([0-5][0-9]))?\\s*(a\\.?m|p\\.?m)(?![\\p{L}\\p{N}])",RegexOption.IGNORE_CASE).replace(result) { m ->
            val firstMinute=m.groupValues[2].ifBlank { "0" }.toInt();val lastMinute=m.groupValues[5].ifBlank { "0" }.toInt()
            val lastHour=hour12(m.groupValues[4].toInt(),m.groupValues[6])
            var firstHour=hour12(m.groupValues[1].toInt(),m.groupValues[3].ifBlank { m.groupValues[6] })
            if(m.groupValues[3].isBlank() && firstHour*60+firstMinute>lastHour*60+lastMinute)firstHour=(firstHour+12)%24
            range(time(firstHour,firstMinute),time(lastHour,lastMinute))
        }
        result=Regex("(?<![\\p{L}\\p{N}:])([1-9]|1[0-2])(?::([0-5][0-9]))?\\s*(a\\.?m|p\\.?m)(?![\\p{L}\\p{N}])",RegexOption.IGNORE_CASE).replace(result) { m ->time(hour12(m.groupValues[1].toInt(),m.groupValues[3]),m.groupValues[2].ifBlank { "0" }.toInt()) }
        result=Regex("(?<![\\p{L}\\p{N}:+-])([01]?[0-9]|2[0-3]):([0-5][0-9])"+separator+"([01]?[0-9]|2[0-3]):([0-5][0-9])(?![0-9:])").replace(result) { m ->range(time(m.groupValues[1].toInt(),m.groupValues[2].toInt()),time(m.groupValues[3].toInt(),m.groupValues[4].toInt())) }
        result=Regex("(?<![\\p{L}\\p{N}:+-])([01]?[0-9]|2[0-3]):([0-5][0-9])(?![0-9:])").replace(result) { m ->time(m.groupValues[1].toInt(),m.groupValues[2].toInt()) }
        result=Regex("(?<![\\p{L}\\p{N}.])([0-9]{1,9})\\s+of\\s+([0-9]{1,9})(?![\\p{L}\\p{N}]|\\.[0-9])").replace(result) { m ->number(m.groupValues[1].toLong())+" of "+number(m.groupValues[2].toLong()) }
        result=Regex("\\b([0-9]{1,2})(?:st|nd|rd|th)\\b",RegexOption.IGNORE_CASE).replace(result) { m ->m.groupValues[1].toInt().takeIf { it in 1..31 }?.let { ordinal(it) } ?: m.value }
        result=Regex("(?<![\\p{L}\\p{N}.,])([0-9][0-9,]*(?:\\.[0-9]+)?)(?=\\s+(?:sessions?|workouts?|days?|weeks?|months?|years?|times?|minutes?|hours?|seconds?|miss(?:es)?|routines?|steps?)\\b)",RegexOption.IGNORE_CASE).replace(result) { m ->decimal(m.value) ?: m.value }
        result=Regex("(?<![\\p{L}\\p{N}.,])([0-9][0-9,]*(?:\\.[0-9]+)?)%").replace(result) { m ->decimal(m.groupValues[1])?.plus(" percent") ?: m.value }
        return result
    }
    private fun normalizeDates(text:String):String {
        // Retain the stated offset instead of guessing the routine's timezone.
        val timestamps=Regex("(?<![\\p{L}\\p{N}-])[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?(?:Z|[+-][0-9]{2}:[0-9]{2})?(?![\\p{L}\\p{N}.:+-])").replace(text) { m ->
            runCatching {
                val offset=runCatching { OffsetDateTime.parse(m.value) }.getOrNull()
                val local=offset?.toLocalDateTime() ?: LocalDateTime.parse(m.value)
                val seconds=if(local.second==0)"" else " and "+number(local.second.toLong())+if(local.second==1)" second" else " seconds"
                val zone=offset?.offset?.totalSeconds?.let { value ->
                    if(value==0)" UTC" else {
                        val absolute=kotlin.math.abs(value);val hours=absolute/3600;val minutes=absolute%3600/60
                        " UTC "+(if(value<0)"minus " else "plus ")+number(hours.toLong())+(if(hours==1)" hour" else " hours")+
                            if(minutes==0)"" else " "+number(minutes.toLong())+(if(minutes==1)" minute" else " minutes")
                    }
                }.orEmpty()
                date(local.toLocalDate())+" at "+time(local.hour,local.minute)+seconds+zone
            }.getOrDefault(m.value)
        }
        return Regex("(?<![\\p{L}\\p{N}-])[0-9]{4}-[0-9]{2}-[0-9]{2}(?![\\p{L}\\p{N}:-])").replace(timestamps) { m ->runCatching { date(LocalDate.parse(m.value)) }.getOrDefault(m.value) }
    }
}
