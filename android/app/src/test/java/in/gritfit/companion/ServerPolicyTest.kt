package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class ServerPolicyTest {
    @Test fun exportsUseOnlyShortJsonFilenames() {
        assertTrue(ServerPolicy.exportFilename("gritfit-export.json"))
        assertTrue(ServerPolicy.exportFilename("gritfit-recovery-code.json"))
        listOf("../private.json", "folder/private.json", "file\\name.json", "exportXjson", "export.txt", ".json", "x".repeat(101) + ".json").forEach {
            assertFalse(it, ServerPolicy.exportFilename(it))
        }
    }
    private fun rejects(value: String, debug: Boolean = false) {
        assertThrows(IllegalArgumentException::class.java) { ServerPolicy.normalize(value,debug) }
    }

    @Test fun canonicalOriginsDoNotDependOnTrailingSlashesCaseOrDefaultPorts() {
        assertEquals("https://example.org",ServerPolicy.normalize(" HTTPS://Example.org:443/ ",false))
        assertEquals("https://example.org:8443",ServerPolicy.normalize("https://example.org:8443",false))
    }
    @Test fun releaseBuildNeverSendsCredentialsOverHttp() {
        listOf("http://example.org","http://192.168.1.2:8000","http://10.0.2.2:8000","http://localhost:8000").forEach { rejects(it) }
    }
    @Test fun debugHttpIsLimitedToExplicitPrivateIpAddressesAndLocalhost() {
        listOf("http://192.168.1.2:8000","http://10.0.2.2:8000","http://172.16.1.3:8000","http://172.31.255.255","http://127.0.0.1","http://localhost").forEach {
            assertTrue(ServerPolicy.normalize(it,true).startsWith("http://"))
        }
        listOf("http://example.org","http://8.8.8.8","http://172.15.1.1","http://172.32.1.1","http://192.169.1.1","http://192.168.999.1","http://192.168.01.2").forEach { rejects(it,true) }
    }
    @Test fun serverInputCannotSmuggleCredentialsPathsFragmentsOrAnotherScheme() {
        listOf("https://user:password@example.org","https://example.org/api","https://example.org/?token=abc",
            "https://example.org/#home","javascript:alert(1)","file:///etc/passwd","ftp://example.org",
            "https://example.org:0","https://example.org:65536","https://example.org/%2e%2e","https://").forEach { rejects(it,true) }
    }
    @Test fun nativeBridgeAndApiOriginChecksRejectSiblingHostsPortsAndDowngrades() {
        val origin = "https://example.org"
        assertTrue(ServerPolicy.sameOrigin(origin,"https://EXAMPLE.org:443/api/state#home"))
        listOf("https://example.org.attacker.org","https://example.org:8443","http://example.org",
            "https://example.org@attacker.org","https://attacker@example.org","content://example.org/file","about:blank").forEach {
            assertFalse(it,ServerPolicy.sameOrigin(origin,it))
        }
    }
    @Test fun externalNavigationDoesNotLaunchArbitraryAndroidIntents() {
        assertTrue(ServerPolicy.externalLink("https://provider.example/checkout?reference=123"))
        listOf("intent://provider.example","javascript:alert(1)","http://provider.example","file:///tmp/a","https://user@provider.example").forEach {
            assertFalse(ServerPolicy.externalLink(it))
        }
    }
}
