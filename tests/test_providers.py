import hashlib
import hmac
import json
import unittest
import httpx

from backend.providers import Gnani, PineLabs, ProviderError, WhatsApp, provider_status


class Providers(unittest.TestCase):
    def client(self, handler):
        return httpx.Client(transport=httpx.MockTransport(handler))

    def test_missing_keys_do_not_make_network_calls(self):
        with self.assertRaises(ProviderError):
            Gnani({}, self.client(lambda r: self.fail("network called"))).embedding(b"audio", "audio/wav")

    def test_key_alone_never_enables_paid_service(self):
        with self.assertRaises(ProviderError):
            Gnani({"GNANI_API_KEY":"test-only"}, self.client(lambda r:self.fail("network called"))).embedding(b"audio", "audio/wav")

    def test_gnani_embedding_uses_actual_response_contract(self):
        def handler(r):
            self.assertEqual(r.url.path,"/api/v1/tts/voice-clone/embeddings")
            self.assertIn(b'name="audio_file"', r.content)
            return httpx.Response(200,json={"data":{"voice_clone_embedding":{"embedding":"abc","shape":[1,768],"dtype":"torch.bfloat16"}}})
        result=Gnani({"GRITFIT_ENABLE_EXTERNAL":"true","GNANI_API_KEY":"test-only"},self.client(handler)).embedding(b"audio","audio/wav")
        self.assertEqual(result["embedding"],"abc")

    def test_voice_synthesis_refuses_words_not_from_saved_reason(self):
        with self.assertRaises(ProviderError):
            Gnani({"GRITFIT_ENABLE_EXTERNAL":"true","GNANI_API_KEY":"test-only"},self.client(lambda r:self.fail("network called"))).synthesize("invented", {}, "saved reason")

    def test_plural_capture_uses_put_and_unique_reference(self):
        def handler(r):
            if r.url.path.endswith('/token'):
                return httpx.Response(200,json={"access_token":"test-token"})
            self.assertEqual(r.method,"PUT")
            self.assertEqual(r.url.path,"/api/pay/v1/orders/order1/capture")
            self.assertEqual(json.loads(r.content)["merchant_capture_reference"],"capture1")
            return httpx.Response(200,json={"data":{"order_id":"order1","status":"PROCESSED"}})
        p=PineLabs({"GRITFIT_ENABLE_EXTERNAL":"true","PINELABS_CLIENT_ID":"test","PINELABS_CLIENT_SECRET":"test"},self.client(handler))
        self.assertEqual(p.capture("order1",100,"capture1")["status"],"PROCESSED")

    def test_payment_timeout_is_unknown_and_never_retried(self):
        calls=[]
        def handler(r):
            calls.append(r.url.path)
            if r.url.path.endswith('/token'):return httpx.Response(200,json={"access_token":"test"})
            raise httpx.ReadTimeout("timeout")
        p=PineLabs({"GRITFIT_ENABLE_EXTERNAL":"true","PINELABS_CLIENT_ID":"test","PINELABS_CLIENT_SECRET":"test"},self.client(handler))
        with self.assertRaises(ProviderError) as error:p.create("ref1",100)
        self.assertIn("reconcile",str(error.exception).lower())
        self.assertEqual(len(calls),2)

    def test_whatsapp_signature_rejects_tampering(self):
        body=b'{"test":true}'
        signature="sha256="+hmac.new(b"secret",body,hashlib.sha256).hexdigest()
        self.assertTrue(WhatsApp.valid_signature(body,signature,"secret"))
        self.assertFalse(WhatsApp.valid_signature(body+b" ",signature,"secret"))
        self.assertFalse(WhatsApp.valid_signature(body,signature,""))

    def test_whatsapp_refuses_arbitrary_recipient(self):
        w=WhatsApp({"GRITFIT_ENABLE_EXTERNAL":"true","WHATSAPP_TOKEN":"test","WHATSAPP_PHONE_NUMBER_ID":"id","WHATSAPP_API_VERSION":"v26.0","GRITFIT_TEST_PHONE":"+911111111111"},self.client(lambda r:self.fail("network called")))
        with self.assertRaises(ProviderError):w.send_template("+912222222222","soft_nudge",[])

    def test_status_never_returns_credentials(self):
        result=json.dumps(provider_status({"GNANI_API_KEY":"private-value"}))
        self.assertNotIn("private-value",result)
        self.assertIn("Gnani",result)


if __name__=='__main__':unittest.main()
