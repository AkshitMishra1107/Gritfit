package `in`.gritfit.companion

/** Invalidates late recognition and voice-initialization callbacks after stop. */
class VoiceRequestPolicy {
    @Volatile private var generation=0L
    @Synchronized fun next():Long { generation++;return generation }
    fun current(token:Long)=token==generation
}
