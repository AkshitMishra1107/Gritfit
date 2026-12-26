package `in`.gritfit.companion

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
        val part=when(hour){in 0..5->"at night";in 6..11->"in the morning";in 12..16->"in the afternoon";else->"in the evening"}
        return number(h.toLong())+when{minute==0->"";minute<10->" oh "+number(minute.toLong());else->" "+number(minute.toLong())}+" "+part
    }
    fun normalize(text:String):String {
        var result=Regex("(?:â‚¹|INR\\s*)([0-9][0-9,]*)").replace(text) { m ->
            m.groupValues[1].replace(",","").toLongOrNull()?.takeIf { it in 0..999999999 }?.let { number(it)+if(it==1L)" rupee" else " rupees" } ?: m.value
        }
        result=Regex("([01]?[0-9]|2[0-3]):([0-5][0-9])\\s*(?:[–—-]|to)\\s*([01]?[0-9]|2[0-3]):([0-5][0-9])").replace(result) { m ->
            val first=time(m.groupValues[1].toInt(),m.groupValues[2].toInt());val last=time(m.groupValues[3].toInt(),m.groupValues[4].toInt())
            val shared=listOf(" in the morning"," in the afternoon"," in the evening"," at night").firstOrNull { first.endsWith(it) && last.endsWith(it) }
            (if(shared==null)first else first.removeSuffix(shared))+" to "+last
        }
        result=Regex("(?<![0-9])([01]?[0-9]|2[0-3]):([0-5][0-9])(?![0-9])").replace(result) { m->time(m.groupValues[1].toInt(),m.groupValues[2].toInt()) }
        return result
    }
}
