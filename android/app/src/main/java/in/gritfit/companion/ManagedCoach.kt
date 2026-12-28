package `in`.gritfit.companion

import java.net.HttpURLConnection
import java.net.URI
import java.net.URL

/** A public build-time origin, never a URL or credential supplied by WebView. */
object ManagedCoachPolicy {
    const val DAILY_REQUESTS=10
    fun origin(value:String):String {
        val uri=runCatching { URI(value) }.getOrElse { throw IllegalArgumentException("Invalid coach service origin.") }
        require(uri.scheme=="https" && uri.rawUserInfo==null && uri.port == -1 && uri.rawQuery==null && uri.rawFragment==null &&
            uri.rawPath in setOf("","/") && uri.host?.matches(Regex("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.workers\\.dev"))==true) {
            "The coach service must use its fixed HTTPS workers.dev origin."
        }
        return "https://${uri.host}"
    }
    fun validToken(value:String)=value.matches(Regex("[A-Za-z0-9_-]{43}"))
    fun activationExpiry(value:String,now:Long=System.currentTimeMillis()):Long {
        val expiry=runCatching { java.time.Instant.parse(value).toEpochMilli() }.getOrElse { throw IllegalArgumentException("The coach service returned an invalid activation expiry.") }
        require(expiry>now && expiry-now<=8L*24*60*60*1000){"The coach service returned an invalid activation expiry."}
        return expiry
    }
    fun authFailed(status:Int)=status==401 || status==403
    fun failure(status:Int)=when(status) {
        401,403->"Your private coach activation expired or was refused. Activate again explicitly; this request was not retried."
        402->"The coach service has no available free provider allocation. Cloud coaching is paused."
        429->"The free coach service limit has been reached. Cloud coaching is paused until you explicitly reconnect."
        503->"The free coach service is unavailable or has no available allocation. Try offline coaching."
        in 300..399->"The coach service redirected the request. The redirect was refused."
        else->"The coach service could not complete this request. No automatic retry was made."
    }
}

/** Same provider-compatible body, but only an anonymous install token crosses this connection. */
internal class ManagedCoachTransport(origin:String):GnaniTransport {
    private val origin=ManagedCoachPolicy.origin(origin)
    override fun execute(request:GnaniHttpRequest,call:GnaniCall):GnaniHttpResponse {
        require(ManagedCoachPolicy.validToken(request.key)){"Activate the private coach on this phone first."}
        require(GnaniPolicy.officialPath(request.path))
        require(request.bytes.size in 1..1_000_000 && request.maximumBytes in 1..8_000_000)
        require(request.contentType=="application/json" || request.contentType.startsWith("multipart/form-data; boundary=gritfit-"))
        return exchange(request.path,"POST",request.contentType,request.bytes,request.maximumBytes,call,request.key)
    }
    fun health(call:GnaniCall)=exchange("/health","GET","application/json",byteArrayOf(),16384,call)
    fun install(call:GnaniCall)=exchange("/install","POST","application/json","{}".toByteArray(),16384,call)
    private fun exchange(path:String,method:String,type:String,bytes:ByteArray,maximum:Int,call:GnaniCall,token:String?=null):GnaniHttpResponse {
        require(path in setOf("/health","/install",GnaniPolicy.CHAT_PATH,GnaniPolicy.TTS_PATH,GnaniPolicy.STT_PATH))
        require(bytes.size<=1_000_000 && maximum in 1..8_000_000)
        call.checkActive()
        val connection=URL(origin+path).openConnection() as HttpURLConnection
        try {
            call.attach(connection)
            connection.connectTimeout=10000;connection.readTimeout=45000
            connection.instanceFollowRedirects=false;connection.requestMethod=method
            connection.setRequestProperty("Accept",if(path==GnaniPolicy.TTS_PATH)"audio/wav" else "application/json")
            if(token!=null)connection.setRequestProperty("X-Gritfit-Device-Token",token)
            if(method=="POST") {
                connection.doOutput=true;connection.setRequestProperty("Content-Type",type)
                connection.setFixedLengthStreamingMode(bytes.size)
                connection.outputStream.use { it.write(bytes) }
            }
            call.checkActive()
            val status=connection.responseCode
            val data=(if(status in 200..299)connection.inputStream else connection.errorStream)?.use {
                GnaniHttp.readBounded(it,if(status in 200..299)maximum else 8192)
            } ?: byteArrayOf()
            try { call.checkActive();return GnaniHttpResponse(status,connection.contentType.orEmpty(),data) }
            catch(e:Exception) { data.fill(0);throw e }
        } finally { connection.disconnect() }
    }
}
