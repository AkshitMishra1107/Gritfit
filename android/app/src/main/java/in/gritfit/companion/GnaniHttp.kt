package `in`.gritfit.companion

import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.CancellationException
import java.util.concurrent.locks.ReentrantLock

class GnaniHttpRequest(val path:String,val key:String,val contentType:String,val bytes:ByteArray,val maximumBytes:Int) {
    override fun toString()="GnaniHttpRequest(path=$path, credential=redacted, bytes=${bytes.size})"
}
data class GnaniHttpResponse(val status:Int,val contentType:String,val bytes:ByteArray)
fun interface GnaniTransport { fun execute(request:GnaniHttpRequest,call:GnaniCall):GnaniHttpResponse }

class GnaniCall {
    @Volatile private var cancelled=false
    private var connection:HttpURLConnection?=null
    @Synchronized fun attach(value:HttpURLConnection) { checkActive();connection=value }
    @Synchronized fun cancel() { cancelled=true;connection?.disconnect();connection=null }
    fun checkActive() { if(cancelled)throw CancellationException("Gnani request cancelled.") }
}

/** Single fixed origin, no redirects or automatic retries, no provider error-body logging. */
class GnaniHttp(private val transport:GnaniTransport=UrlTransport()) {
    internal val liveNetwork:Boolean get()=transport is UrlTransport || transport is ManagedCoachTransport
    fun post(path:String,key:String,contentType:String,bytes:ByteArray,maximumBytes:Int,call:GnaniCall):GnaniHttpResponse {
        require(GnaniPolicy.officialPath(path)){"Unsupported Gnani endpoint."}
        require(key.length in 8..2000 && key.none { it.isISOControl() }){"Enter a valid Gnani API key in the native settings."}
        require(contentType=="application/json" || contentType.startsWith("multipart/form-data; boundary=gritfit-"))
        require(bytes.size in 1..1_000_000 && maximumBytes in 1..8_000_000)
        call.checkActive()
        val request=GnaniHttpRequest(path,key,contentType,bytes,maximumBytes)
        val response=if(liveNetwork) {
            gate.lockInterruptibly()
            try {
                call.checkActive()
                val wait=1100L-(System.nanoTime()-lastStartNanos)/1_000_000
                if(wait>0)Thread.sleep(wait)
                call.checkActive();lastStartNanos=System.nanoTime()
                transport.execute(request,call)
            } finally { gate.unlock() }
        } else transport.execute(request,call)
        try {
            call.checkActive()
            check(response.bytes.size<=maximumBytes){"Gnani returned a response beyond this phone's limit."}
            return response
        } catch(e:Exception) { response.bytes.fill(0);throw e }
    }
    companion object {
        private val gate=ReentrantLock(true)
        private var lastStartNanos=0L
        internal fun readBounded(input:InputStream,maximum:Int):ByteArray {
            val output=ByteArrayOutputStream();val buffer=ByteArray(8192)
            while(true) { val n=input.read(buffer);if(n<0)break;check(output.size()<=maximum-n){"Gnani response exceeded the local limit."};output.write(buffer,0,n) }
            return output.toByteArray()
        }
    }
    private class UrlTransport:GnaniTransport {
        override fun execute(request:GnaniHttpRequest,call:GnaniCall):GnaniHttpResponse {
            val connection=URL(GnaniPolicy.HOST+request.path).openConnection() as HttpURLConnection
            try {
                call.attach(connection)
                connection.connectTimeout=10000;connection.readTimeout=30000
                connection.instanceFollowRedirects=false;connection.requestMethod="POST";connection.doOutput=true
                connection.setRequestProperty("X-API-Key-ID",request.key)
                connection.setRequestProperty("Content-Type",request.contentType)
                connection.setRequestProperty("Accept",if(request.path==GnaniPolicy.TTS_PATH)"audio/wav" else "application/json")
                connection.setFixedLengthStreamingMode(request.bytes.size)
                connection.outputStream.use { it.write(request.bytes) }
                call.checkActive()
                val status=connection.responseCode
                val stream=if(status in 200..299)connection.inputStream else connection.errorStream
                val data=stream?.use { readBounded(it,if(status in 200..299)request.maximumBytes else 8192) } ?: byteArrayOf()
                return GnaniHttpResponse(status,connection.contentType.orEmpty(),data)
            } finally { connection.disconnect() }
        }
    }
}
