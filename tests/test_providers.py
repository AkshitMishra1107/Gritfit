from unittest.mock import patch
import os
import base64
import hashlib
import hmac
import json
import unittest
from urllib.parse import parse_qs
from xml.etree import ElementTree
import httpx

from backend.providers import Gnani, PineLabs, ProviderError, Twilio, WhatsApp, provider_status


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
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
        result=Gnani({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL":"true","GNANI_API_KEY":"test-only"},self.client(handler)).embedding(b"audio","audio/wav")
        self.assertEqual(result["embedding"],"abc")

    def test_voice_synthesis_refuses_words_not_from_saved_reason(self):
        with self.assertRaises(ProviderError):
            Gnani({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL":"true","GNANI_API_KEY":"test-only"},self.client(lambda r:self.fail("network called"))).synthesize("invented", {}, "saved reason")

    def test_plural_capture_uses_put_and_unique_reference(self):
        def handler(r):
            if r.url.path.endswith('/token'):
                return httpx.Response(200,json={"access_token":"test-token"})
            self.assertEqual(r.method,"PUT")
            self.assertEqual(r.url.path,"/api/pay/v1/orders/order1/capture")
            self.assertEqual(json.loads(r.content)["merchant_capture_reference"],"capture1")
            return httpx.Response(200,json={"data":{"order_id":"order1","status":"PROCESSED"}})
        p=PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL":"true","PINELABS_CLIENT_ID":"test","PINELABS_CLIENT_SECRET":"test"},self.client(handler))
        self.assertEqual(p.capture("order1",100,"capture1")["status"],"PROCESSED")

    def test_payment_timeout_is_unknown_and_never_retried(self):
        calls=[]
        def handler(r):
            calls.append(r.url.path)
            if r.url.path.endswith('/token'):return httpx.Response(200,json={"access_token":"test"})
            raise httpx.ReadTimeout("timeout")
        p=PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL":"true","PINELABS_CLIENT_ID":"test","PINELABS_CLIENT_SECRET":"test"},self.client(handler))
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
        w=WhatsApp({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL":"true","WHATSAPP_TOKEN":"test","WHATSAPP_PHONE_NUMBER_ID":"id","WHATSAPP_API_VERSION":"v26.0","GRITFIT_TEST_PHONE":"+911111111111"},self.client(lambda r:self.fail("network called")))
        with self.assertRaises(ProviderError):w.send_template("+912222222222","soft_nudge",[])

    def test_status_never_returns_credentials(self):
        result=json.dumps(provider_status({"GNANI_API_KEY":"private-value"}))
        self.assertNotIn("private-value",result)
        self.assertIn("Gnani",result)

    def test_pinelabs_status_requires_signed_webhook_secret(self):
        base = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "client",
                "PINELABS_CLIENT_SECRET": "secret"}
        status = next(item for item in provider_status(base) if item["id"] == "pinelabs")
        self.assertFalse(status["configured"])
        self.assertIn("PINELABS_WEBHOOK_SECRET", status["required_variables"])
        base["PINELABS_WEBHOOK_SECRET"] = "c2lnbmluZy1rZXk="
        status = next(item for item in provider_status(base) if item["id"] == "pinelabs")
        self.assertTrue(status["configured"])
        self.assertTrue(status["enabled"])
        base["PINELABS_WEBHOOK_SECRET"] = "not-base64"
        status = next(item for item in provider_status(base) if item["id"] == "pinelabs")
        self.assertFalse(status["configured"])

    def test_gnani_synthesis_preserves_exact_reason_and_embedding(self):
        reason = "I want the energy to play with my daughter."
        embedding = {"embedding": "YWJj", "shape": [1, 768], "dtype": "torch.bfloat16"}
        audio = b"RIFFtest-WAVE-audio"
        def handler(request):
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/v1/tts/inference")
            self.assertEqual(request.headers["X-API-Key-ID"], "test-only")
            payload = json.loads(request.content)
            self.assertEqual(payload["text"], reason)
            self.assertEqual(payload["speaker_embedding"], embedding)
            self.assertEqual(payload["audio_config"]["container"], "wav")
            return httpx.Response(200, content=audio, headers={"Content-Type": "audio/wav"})
        provider = Gnani({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "GNANI_API_KEY": "test-only"}, self.client(handler))
        self.assertEqual(provider.synthesize(reason, embedding, reason), audio)

    def test_gnani_transcription_uses_multipart_and_top_level_transcript(self):
        def handler(request):
            self.assertEqual(request.url.path, "/stt/v3")
            self.assertIn(b'name="audio_file"', request.content)
            self.assertIn(b'name="language_code"', request.content)
            self.assertIn(b"hi-IN", request.content)
            return httpx.Response(200, json={"success": True, "transcript": "मैं वापस आऊंगा"})
        provider = Gnani({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "GNANI_API_KEY": "test-only"}, self.client(handler))
        self.assertEqual(provider.transcribe(b"audio", "audio/wav", "hi-IN"), "मैं वापस आऊंगा")

    def test_gnani_malformed_embedding_envelope_is_a_safe_provider_error(self):
        provider = Gnani({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "GNANI_API_KEY": "test-only"},
                         self.client(lambda request: httpx.Response(200, json={"data": None})))
        with self.assertRaises(ProviderError):
            provider.embedding(b"audio", "audio/wav")

    def test_gnani_malformed_transcript_envelope_is_a_safe_provider_error(self):
        provider = Gnani({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "GNANI_API_KEY": "test-only"},
                         self.client(lambda request: httpx.Response(200, json=[])))
        with self.assertRaises(ProviderError):
            provider.transcribe(b"audio", "audio/wav")

    def test_http_error_never_exposes_vendor_error_body_or_credentials(self):
        private = "private-api-key-value"
        provider = Gnani({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "GNANI_API_KEY": private},
                         self.client(lambda request: httpx.Response(403, json={"error": private})))
        with self.assertRaises(ProviderError) as error:
            provider.embedding(b"audio", "audio/wav")
        self.assertNotIn(private, str(error.exception))

    def test_plural_get_and_cancel_use_uat_paths_and_safe_receipts(self):
        requests = []
        def handler(request):
            self.assertEqual(request.url.host, "pluraluat.v2.pinepg.in")
            if request.url.path.endswith("/token"):
                return httpx.Response(200, json={"access_token": "test-token"})
            requests.append(request)
            return httpx.Response(200, json={"data": {"order_id": "order1", "status": "AUTHORIZED",
                "purchase_details": {"customer": {"email_id": "private@example.test"}}, "order_token": "private-order-token"}})
        provider = PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "test", "PINELABS_CLIENT_SECRET": "test"}, self.client(handler))
        receipt = provider.get("order1")
        provider.cancel("order1")
        self.assertEqual([(r.method, r.url.path) for r in requests], [
            ("GET", "/api/pay/v1/orders/order1"), ("PUT", "/api/pay/v1/orders/order1/cancel")])
        self.assertEqual(receipt["order_id"], "order1")
        self.assertNotIn("purchase_details", receipt)
        self.assertNotIn("order_token", receipt)

    def test_plural_requests_have_distinct_correlation_identifiers(self):
        request_ids = []
        def handler(request):
            self.assertIn("Request-ID", request.headers)
            self.assertIn("Request-Timestamp", request.headers)
            request_ids.append(request.headers["Request-ID"])
            if request.url.path.endswith("/token"):
                return httpx.Response(200, json={"access_token": "test-token"})
            return httpx.Response(200, json={"data": {"order_id": "order1", "status": "AUTHORIZED"}})
        provider = PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "test", "PINELABS_CLIENT_SECRET": "test"}, self.client(handler))
        provider.get("order1")
        self.assertEqual(len(set(request_ids)), 2)

    def test_plural_missing_order_receipt_is_not_success(self):
        def handler(request):
            return httpx.Response(200, json={"access_token": "test-token"} if request.url.path.endswith("/token") else {})
        provider = PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "test", "PINELABS_CLIENT_SECRET": "test"}, self.client(handler))
        with self.assertRaises(ProviderError):
            provider.cancel("order1")

    def test_whatsapp_template_returns_message_receipt_without_contact_data(self):
        def handler(request):
            self.assertEqual(request.url.host, "graph.facebook.com")
            self.assertEqual(request.url.path, "/v26.0/123456/messages")
            self.assertEqual(request.headers["Authorization"], "Bearer test-token")
            payload = json.loads(request.content)
            self.assertEqual(payload["template"]["name"], "soft_nudge")
            self.assertEqual(payload["template"]["components"][0]["parameters"], [{"type": "text", "text": "Alex"}])
            return httpx.Response(200, json={"messaging_product": "whatsapp", "contacts": [{"input": "911111111111", "wa_id": "911111111111"}],
                "messages": [{"id": "wamid.test1", "message_status": "accepted"}]})
        provider = WhatsApp({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "WHATSAPP_TOKEN": "test-token", "WHATSAPP_PHONE_NUMBER_ID": "123456",
                            "WHATSAPP_API_VERSION": "v26.0", "GRITFIT_TEST_PHONE": "+911111111111"}, self.client(handler))
        receipt = provider.send_template("+911111111111", "soft_nudge", ["Alex"])
        self.assertEqual(receipt, {"sid": "wamid.test1", "status": "accepted"})

    def test_whatsapp_missing_message_receipt_is_not_success(self):
        provider = WhatsApp({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "WHATSAPP_TOKEN": "test-token", "WHATSAPP_PHONE_NUMBER_ID": "123456",
                            "WHATSAPP_API_VERSION": "v26.0", "GRITFIT_TEST_PHONE": "+911111111111"},
                            self.client(lambda request: httpx.Response(200, json={"messaging_product": "whatsapp"})))
        with self.assertRaises(ProviderError):
            provider.send_template("+911111111111", "soft_nudge", [])

    def test_twilio_signature_matches_official_documentation_vector(self):
        url = "https://example.com/myapp.php?foo=1&bar=2"
        form = {"CallSid": "CA1234567890ABCDE", "Caller": "+14158675310", "Digits": "1234", "From": "+14158675310", "To": "+18005551212"}
        self.assertTrue(Twilio.valid_signature(url, form, "L/OH5YylLD5NRKLltdqwSvS0BnU=", "12345"))
        self.assertFalse(Twilio.valid_signature(url + "&injected=true", form, "L/OH5YylLD5NRKLltdqwSvS0BnU=", "12345"))
        self.assertFalse(Twilio.valid_signature(url, form, "L/OH5YylLD5NRKLltdqwSvS0BnU=", ""))

    def test_twilio_call_escapes_media_and_callback_urls_in_twiml(self):
        audio_url = "https://gritfit.example/media/test?a=1&b=2"
        callback_url = "https://gritfit.example/webhooks/twilio?source=call&test=1"
        def handler(request):
            self.assertEqual(request.url.path, "/2010-04-01/Accounts/ACtest/Calls.json")
            fields = parse_qs(request.content.decode())
            twiml = ElementTree.fromstring(fields["Twiml"][0])
            self.assertEqual(twiml.find("Play").text, audio_url)
            self.assertEqual(twiml.find("Gather").attrib["action"], callback_url)
            self.assertEqual(fields["StatusCallback"], [callback_url])
            self.assertEqual(fields["To"], ["+911111111111"])
            return httpx.Response(201, json={"sid": "CAtest", "status": "queued", "auth_token": "vendor-private-field", "to": "+911111111111"})
        provider = Twilio({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "ACtest", "TWILIO_AUTH_TOKEN": "test-token",
                           "TWILIO_FROM_NUMBER": "+15555555555", "GRITFIT_TEST_PHONE": "+911111111111"}, self.client(handler))
        self.assertEqual(provider.call("+911111111111", audio_url, callback_url), {"sid": "CAtest", "status": "queued"})

    def test_external_status_requires_both_opt_in_and_credentials(self):
        statuses = provider_status({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"})
        self.assertFalse(any(s["enabled"] for s in statuses))

    def test_plural_hosted_checkout_uses_top_level_redirect_contract(self):
        def handler(request):
            if request.url.path.endswith("/token"):
                return httpx.Response(200, json={"access_token": "test-token"})
            self.assertEqual(request.url.host, "pluraluat.v2.pinepg.in")
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/checkout/v1/orders")
            payload = json.loads(request.content)
            self.assertEqual(payload["integration_mode"], "REDIRECT")
            self.assertIs(payload["pre_auth"], True)
            self.assertEqual(payload["allowed_payment_methods"], ["CARD"])
            self.assertEqual(payload["merchant_order_reference"], "ref1")
            return httpx.Response(200, json={"order_id": "order1", "redirect_url": "https://pluraluat.v2.pinepg.in/checkout/test",
                "token": "private-checkout-token", "response_code": 200, "response_message": "Order Creation Successful."})
        provider = PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "test", "PINELABS_CLIENT_SECRET": "test"}, self.client(handler))
        receipt = provider.checkout("ref1", 100)
        self.assertEqual(receipt, {"order_id": "order1", "redirect_url": "https://pluraluat.v2.pinepg.in/checkout/test", "status": "CREATED"})

    def test_plural_mutation_server_error_is_unknown_and_not_retried(self):
        attempted = []
        def handler(request):
            if request.url.path.endswith("/token"):
                return httpx.Response(200, json={"access_token": "test-token"})
            attempted.append(request)
            return httpx.Response(500, json={"error": "private vendor details"})
        provider = PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "test", "PINELABS_CLIENT_SECRET": "test"}, self.client(handler))
        with self.assertRaises(ProviderError) as error:
            provider.capture("order1", 100, "capture1")
        self.assertIn("unknown", str(error.exception).lower())
        self.assertIn("reconcile", str(error.exception).lower())
        self.assertEqual(len(attempted), 1)

    def test_twilio_signature_supports_multiple_values_per_form_parameter(self):
        url = "https://gritfit.example/webhooks/twilio"
        # Twilio's SDK sorts parameter names and every distinct value per name.
        form = {"SpeechResult": ["yes", "again", "yes"], "CallSid": ["CA123"]}
        material = url + "CallSidCA123SpeechResultagainSpeechResultyes"
        signature = base64.b64encode(hmac.new(b"test-token", material.encode(), hashlib.sha1).digest()).decode()
        self.assertTrue(Twilio.valid_signature(url, form, signature, "test-token"))

    def test_plural_malformed_mutation_response_requires_reconciliation(self):
        def handler(request):
            if request.url.path.endswith("/token"):
                return httpx.Response(200, json={"access_token": "test-token"})
            return httpx.Response(200, content=b"not-json")
        provider = PineLabs({"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "test", "PINELABS_CLIENT_SECRET": "test"}, self.client(handler))
        with self.assertRaises(ProviderError) as error:
            provider.cancel("order1")
        self.assertIn("unknown", str(error.exception).lower())
        self.assertIn("reconcile", str(error.exception).lower())


if __name__=='__main__':unittest.main()
