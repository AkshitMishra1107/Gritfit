package `in`.gritfit.companion

import java.time.LocalDate

/** Conservative local ceilings; these are never a claim about the provider's balance. */
object GnaniPolicy {
    const val HOST="https://api.vachana.ai"
    const val CHAT_PATH="/v1/chat/completions"
    const val TTS_PATH="/api/v1/tts/inference"
    const val STT_PATH="/stt/v3"
    const val INPUT_CHARS=14000
    const val REPLY_CHARS=1800
    const val OUTPUT_TOKENS=384
    const val SPEECH_CHARS=1800
    const val RECORD_SECONDS=25
    const val DAILY_INPUT_CHARS=100000
    const val DAILY_OUTPUT_TOKENS=8000
    const val DAILY_SPEECH_CHARS=20000
    const val DAILY_STT_SECONDS=600
    const val DEFAULT_DAILY_REQUESTS=60
    const val MAX_DAILY_REQUESTS=120
    fun officialPath(path:String)=path in setOf(CHAT_PATH,TTS_PATH,STT_PATH)
    fun voice(gender:String,style:String):String {
        require(gender in setOf("female","male") && style in setOf("warm","energetic")){"Choose a supported voice and delivery."}
        return when { gender=="female" && style=="warm"->"Poorvi";gender=="female"->"Trupti";style=="warm"->"Shlok";else->"Pranav" }
    }
    fun blocks(status:Int)=status in setOf(401,402,403,429)
    fun dayMayReset(saved:String,today:String):Boolean = runCatching { LocalDate.parse(today)>LocalDate.parse(saved) }.getOrDefault(saved.isBlank())
    fun fits(used:Int,requested:Int,maximum:Int)=used>=0 && requested>=0 && requested<=maximum && used<=maximum-requested
}
