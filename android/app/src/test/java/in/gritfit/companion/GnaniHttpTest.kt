package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test
import java.io.ByteArrayInputStream
import java.util.concurrent.CancellationException

class GnaniHttpTest {
    private val key="private-test-key"
    @Test fun onlyFixedOfficialEndpointsCanReceiveCredentials() {
        var count=0
        val http=GnaniHttp(GnaniTransport { _,_->count++;GnaniHttpResponse(200,"application/json",byteArrayOf(1)) })
        listOf("https://example.com/v1/chat/completions","//example.com/stt/v3","/v1/chat/completions?key=x","/../stt/v3").forEach { path ->
            assertThrows(IllegalArgumentException::class.java){http.post(path,key,"application/json",byteArrayOf(1),10,GnaniCall())}
        }
        assertEquals(0,count)
        http.post(GnaniPolicy.CHAT_PATH,key,"application/json",byteArrayOf(1),10,GnaniCall())
        assertEquals(1,count)
        assertFalse(http.liveNetwork)
    }
    @Test fun failureAndRedirectAreNeverAutomaticallyRetried() {
        var count=0
        val http=GnaniHttp(GnaniTransport { request,_->count++;assertFalse(request.toString().contains(key));GnaniHttpResponse(302,"text/plain",byteArrayOf()) })
        assertEquals(302,http.post(GnaniPolicy.CHAT_PATH,key,"application/json",byteArrayOf(1),10,GnaniCall()).status)
        assertEquals(1,count)
    }
    @Test fun cancelledAndOversizedResponsesAreDiscardedAndWiped() {
        val response=byteArrayOf(7,8)
        val http=GnaniHttp(GnaniTransport { _,call->call.cancel();GnaniHttpResponse(200,"audio/wav",response) })
        assertThrows(CancellationException::class.java){http.post(GnaniPolicy.TTS_PATH,key,"application/json",byteArrayOf(1),10,GnaniCall())}
        assertArrayEquals(byteArrayOf(0,0),response)
        val oversized=GnaniHttp(GnaniTransport { _,_->GnaniHttpResponse(200,"audio/wav",ByteArray(11)) })
        assertThrows(IllegalStateException::class.java){oversized.post(GnaniPolicy.TTS_PATH,key,"application/json",byteArrayOf(1),10,GnaniCall())}
    }
    @Test fun boundedStreamStopsBeforeBufferGrowthAndCancelledCallsNeverStart() {
        assertArrayEquals(byteArrayOf(1,2),GnaniHttp.readBounded(ByteArrayInputStream(byteArrayOf(1,2)),2))
        assertThrows(IllegalStateException::class.java){GnaniHttp.readBounded(ByteArrayInputStream(byteArrayOf(1,2,3)),2)}
        var count=0;val call=GnaniCall().also { it.cancel() }
        val http=GnaniHttp(GnaniTransport { _,_->count++;GnaniHttpResponse(200,"",byteArrayOf()) })
        assertThrows(CancellationException::class.java){http.post(GnaniPolicy.STT_PATH,key,"application/json",byteArrayOf(1),10,call)}
        assertEquals(0,count)
    }
}
