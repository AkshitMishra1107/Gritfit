package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

/** Pure JVM checks. No sockets, credentials, provider calls or enrollment. */
class ManagedCoachTest {
    private val origin="https://gritfit-coach.example-account.workers.dev"
    private val token="a".repeat(43)
    @Test fun onlyCompiledWorkersOriginCanBeUsedWithoutUrlDecoration() {
        assertEquals(origin,ManagedCoachPolicy.origin(origin))
        assertEquals(origin,ManagedCoachPolicy.origin("$origin/"))
        listOf("", "http://gritfit-coach.example-account.workers.dev", "https://workers.dev", "https://example.workers.dev",
            "https://127.0.0.1", "https://gritfit-coach.example-account.workers.dev.evil.com", "$origin:443", "$origin/v1", "$origin?x=1", "$origin#x",
            "https://user@gritfit-coach.example-account.workers.dev", "https://GRITFIT-COACH.example-account.workers.dev", "$origin//",
            "https://gritfit_coach.example-account.workers.dev").forEach {
            assertThrows("Rejected origin: $it",IllegalArgumentException::class.java){ManagedCoachPolicy.origin(it)}
        }
    }
    @Test fun invalidCredentialsAndUnlistedRoutesAreRejectedBeforeAnyNetwork() {
        val transport=ManagedCoachTransport(origin)
        listOf("", "short", "x".repeat(44), "a".repeat(42)+"\n", "a".repeat(42)+"+").forEach {
            assertFalse(ManagedCoachPolicy.validToken(it))
            assertThrows(IllegalArgumentException::class.java){transport.execute(GnaniHttpRequest(GnaniPolicy.CHAT_PATH,it,"application/json",byteArrayOf(1),100),GnaniCall())}
        }
        assertTrue(ManagedCoachPolicy.validToken(token))
        listOf("/install","/health","/v1/chat/completions?x=1","https://evil.com/stt/v3").forEach {
            assertThrows(IllegalArgumentException::class.java){transport.execute(GnaniHttpRequest(it,token,"application/json",byteArrayOf(1),100),GnaniCall())}
        }
        assertFalse(GnaniHttpRequest(GnaniPolicy.CHAT_PATH,token,"application/json",byteArrayOf(1),100).toString().contains(token))
    }
    @Test fun activationExpiryMustBeFiniteFutureAndFailuresDemandExplicitAction() {
        val now=java.time.Instant.parse("2026-12-02T00:00:00Z").toEpochMilli()
        assertEquals(now+7L*86400000,ManagedCoachPolicy.activationExpiry("2026-12-09T00:00:00Z",now))
        listOf("", "tomorrow", "2026-12-02T00:00:00Z", "2026-12-01T00:00:00Z", "2026-12-11T00:00:00Z").forEach {
            assertThrows(IllegalArgumentException::class.java){ManagedCoachPolicy.activationExpiry(it,now)}
        }
        assertTrue(ManagedCoachPolicy.authFailed(401));assertTrue(ManagedCoachPolicy.authFailed(403))
        assertFalse(ManagedCoachPolicy.authFailed(429))
        assertTrue(ManagedCoachPolicy.failure(401).contains("not retried"))
        assertTrue(ManagedCoachPolicy.failure(402).contains("no available free"))
        assertTrue(ManagedCoachPolicy.failure(429).contains("explicitly"))
    }
    @Test fun injectedAuthFailureNeverProvisionsRetriesOrMarksLiveAndBoundsStillApply() {
        var calls=0
        val http=GnaniHttp(GnaniTransport { request,_->
            calls++;assertEquals(token,request.key);assertEquals(GnaniPolicy.CHAT_PATH,request.path)
            GnaniHttpResponse(401,"application/json","{\"error\":\"unauthorized\"}".toByteArray())
        })
        assertEquals(401,http.post(GnaniPolicy.CHAT_PATH,token,"application/json",byteArrayOf(1),100,GnaniCall()).status)
        assertEquals(1,calls);assertFalse(http.liveNetwork)
        val oversized=ByteArray(101){7}
        val bounded=GnaniHttp(GnaniTransport { _,_->GnaniHttpResponse(200,"application/json",oversized) })
        assertThrows(IllegalStateException::class.java){bounded.post(GnaniPolicy.CHAT_PATH,token,"application/json",byteArrayOf(1),100,GnaniCall())}
        assertTrue(oversized.all { it==0.toByte() })
        assertThrows(IllegalArgumentException::class.java){http.post(GnaniPolicy.STT_PATH,token,"application/json",ByteArray(1_000_001),100,GnaniCall())}
        assertEquals(1,calls)
    }
}
