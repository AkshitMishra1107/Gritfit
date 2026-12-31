package `in`.gritfit.companion

/** Own focus only after acquisition, and release every partially constructed recording on error. */
internal object RecordingStartPolicy {
    fun <T:Any> start(acquire:()->Boolean,create:()->T,begin:(T)->Unit,release:(T)->Unit,abandon:()->Unit):T {
        check(acquire()){ "Another app is using audio. Try again when it finishes." }
        var resource:T?=null
        try { return create().also { resource=it;begin(it) } }
        catch(error:Throwable) {
            resource?.let { runCatching { release(it) } }
            runCatching { abandon() }
            throw error
        }
    }
}
