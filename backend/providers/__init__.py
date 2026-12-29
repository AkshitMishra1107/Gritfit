"""Credential-isolated provider adapters. All external effects are opt-in.

HTTP contracts are based on vendor docs; live account/UAT verification is still
required. Adapters never decide whether an action is allowed by the domain.
"""
import base64
import hashlib
import hmac
import os
import re
import time
import threading
from datetime import datetime, timezone
from urllib.parse import quote
from uuid import uuid4
from xml.sax.saxutils import escape

import httpx
from ..config import free_only


class ProviderError(RuntimeError):
    pass


class ProviderNotConfigured(ProviderError):
    """The adapter lacks its private server configuration."""


class Provider:
    keys = ()

    def __init__(self, config=None, client=None):
        self.config = os.environ if config is None else config
        self.client = client or httpx.Client(timeout=15, follow_redirects=False, trust_env=False)

    def enabled(self):
        if free_only(self.config):
            raise ProviderError("Free-only mode blocks paid providers. Use the in-app coach and Android reminders.")
        if self.config.get("GRITFIT_ENABLE_EXTERNAL", "").lower() != "true":
            raise ProviderError("External services are disabled. Local mode continues to work.")
        if any(not self.config.get(k) for k in self.keys):
            raise ProviderNotConfigured("Provider is not configured. Add its private server environment variables.")

    @staticmethod
    def unexpected(method):
        if method.upper() not in {"GET", "HEAD", "OPTIONS"}:
            return ProviderError("Provider returned an unexpected response; outcome is unknown. Reconcile before retrying.")
        return ProviderError("Provider returned an unexpected response.")

    def request(self, method, url, **kwargs):
        self.enabled()
        try:
            kwargs.setdefault("timeout", 15)
            kwargs.setdefault("follow_redirects", False)
            response = self.client.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except httpx.TimeoutException:
            raise ProviderError("Provider timeout; outcome may be unknown. Reconcile before retrying.") from None
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code >= 500 and method.upper() not in {"GET", "HEAD", "OPTIONS"}:
                raise ProviderError("Provider server error; outcome is unknown. Reconcile before retrying.") from None
            raise ProviderError("Provider rejected the request or is unavailable. Check its dashboard; no automatic mutation retry was made.") from None
        except httpx.HTTPError:
            raise ProviderError("Provider connection failed; outcome may be unknown. Reconcile before retrying.") from None

    def json(self, method, url, **kwargs):
        try:
            result = self.request(method, url, **kwargs).json()
        except ValueError:
            raise self.unexpected(method) from None
        if not isinstance(result, dict):
            raise self.unexpected(method)
        return result


class Gnani(Provider):
    keys = ("GNANI_API_KEY",)
    base = "https://api.vachana.ai"

    def headers(self):
        return {"X-API-Key-ID": self.config.get("GNANI_API_KEY", "")}

    def embedding(self, audio, mime):
        result = self.json("POST", self.base + "/api/v1/tts/voice-clone/embeddings",
                           headers=self.headers(), files={"audio_file": ("reason.wav", audio, mime)})
        data = result.get("data")
        embedding = data.get("voice_clone_embedding") if isinstance(data, dict) else None
        if not isinstance(embedding, dict) or not embedding.get("embedding"):
            raise ProviderError("Gnani did not return a voice embedding.")
        return embedding

    def synthesize(self, text, speaker_embedding, stored_reason):
        if text != stored_reason:
            raise ProviderError("Cloned speech must match the user's saved reason exactly.")
        payload = {"text": text, "speaker_embedding": speaker_embedding,
                   "audio_config": {"sample_rate": 44100, "num_channels": 1, "sample_width": 2,
                                    "encoding": "linear_pcm", "container": "wav"}}
        if self.config.get("GNANI_TTS_MODEL"):
            payload["model"] = self.config["GNANI_TTS_MODEL"]
        result = self.request("POST", self.base + "/api/v1/tts/inference", headers=self.headers(), json=payload)
        if result.headers.get("content-type", "").startswith("audio/"):
            return result.content
        try:
            value = result.json()
            if isinstance(value, str):
                return base64.b64decode(value, validate=True)
        except (ValueError, TypeError):
            pass
        raise ProviderError("Gnani audio response requires account-specific format verification.")

    def transcribe(self, audio, mime, language="en-IN"):
        result = self.json("POST", self.base + "/stt/v3", headers=self.headers(),
                           files={"audio_file": ("reply.wav", audio, mime)}, data={"language_code": language})
        transcript = result.get("transcript")
        if not isinstance(transcript, str):
            raise ProviderError("Gnani did not return a transcript.")
        return transcript


class PineLabs(Provider):
    keys = ("PINELABS_CLIENT_ID", "PINELABS_CLIENT_SECRET")
    _tokens = {}
    _token_lock = threading.Lock()
    # UAT is deliberate: no code in this version can target real payment rails.
    base = "https://pluraluat.v2.pinepg.in"

    @staticmethod
    def correlation():
        return {"Request-ID": str(uuid4()), "Request-Timestamp": datetime.now(timezone.utc).isoformat()}

    @staticmethod
    def webhook_secret_is_valid(secret):
        try:
            return bool(base64.b64decode(secret, validate=True))
        except (TypeError, ValueError):
            return False

    @staticmethod
    def valid_webhook_signature(webhook_id, timestamp, body, signature, secret, *, now=None, tolerance=300):
        """Verify Pine Labs' versioned HMAC using its Base64-encoded webhook secret."""
        if not isinstance(webhook_id, str) or not webhook_id or not isinstance(body, bytes):
            return False
        try:
            timestamp_value = int(timestamp)
            now_value = datetime.now(timezone.utc).timestamp() if now is None else float(now)
            key = base64.b64decode(secret, validate=True)
        except (TypeError, ValueError, OverflowError):
            return False
        if not key or abs(now_value - timestamp_value) > tolerance:
            return False
        if not isinstance(signature, str) or not signature.startswith("v1,"):
            return False
        version, supplied = signature.split(",", 1)
        if version != "v1" or not supplied:
            return False
        signed = webhook_id.encode() + b"." + str(timestamp).encode() + b"." + body
        expected = base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest()).decode()
        return hmac.compare_digest(expected, supplied)

    def headers(self):
        self.enabled()
        fingerprint = hashlib.sha256((self.config.get("PINELABS_CLIENT_ID", "") + "\0" +
                                      self.config.get("PINELABS_CLIENT_SECRET", "")).encode()).hexdigest()
        with self._token_lock:
            current = time.monotonic()
            cached = self._tokens.get(fingerprint)
            if cached and cached[1] > current:
                token = cached[0]
            else:
                result = self.json("POST", self.base + "/api/auth/v1/token", headers=self.correlation(), json={
                    "client_id": self.config.get("PINELABS_CLIENT_ID", ""),
                    "client_secret": self.config.get("PINELABS_CLIENT_SECRET", ""), "grant_type": "client_credentials"})
                token = result.get("access_token")
                if not isinstance(token, str) or not token:
                    raise ProviderError("Pine Labs did not return an access token.")
                try:
                    lifetime = min(86400, max(0, int(result.get("expires_in", 0))))
                except (TypeError, ValueError):
                    lifetime = 0
                if len(self._tokens) >= 128:
                    self._tokens.clear()
                if lifetime > 30:
                    self._tokens[fingerprint] = (token, current + lifetime - 30)
        return {"Authorization": "Bearer " + token, **self.correlation()}

    @staticmethod
    def order_payload(reference, amount_paise, customer=None, callback_url=None):
        if type(amount_paise) is not int or not 1 <= amount_paise <= 100000:
            raise ProviderError("Sandbox stake must be 1–100000 paise.")
        if not reference or len(reference) > 50:
            raise ProviderError("Invalid merchant order reference.")
        payload = {"merchant_order_reference": reference, "order_amount": {"value": amount_paise, "currency": "INR"},
                   "pre_auth": True, "allowed_payment_methods": ["CARD"], "notes": "Gritfit UAT commitment"}
        if customer:
            payload["purchase_details"] = {"customer": customer}
        if callback_url:
            payload["callback_url"] = callback_url
        return payload

    def order_receipt(self, result, method):
        data = result.get("data")
        if not isinstance(data, dict) or not isinstance(data.get("order_id"), str) or not data["order_id"] or not isinstance(data.get("status"), str) or not data["status"]:
            raise self.unexpected(method)
        return {key: data[key] for key in ("order_id", "status", "challenge_url") if key in data}

    def create(self, reference, amount_paise, customer=None, callback_url=None):
        """Create a payment order; this does not authorize a customer's card."""
        payload = self.order_payload(reference, amount_paise, customer, callback_url)
        return self.order_receipt(self.json("POST", self.base + "/api/pay/v1/orders", headers=self.headers(), json=payload), "POST")

    def checkout(self, reference, amount_paise, customer=None, callback_url=None):
        """Create a UAT hosted checkout link for card pre-authorization."""
        payload = self.order_payload(reference, amount_paise, customer, callback_url)
        payload["integration_mode"] = "REDIRECT"
        result = self.json("POST", self.base + "/api/checkout/v1/orders", headers=self.headers(), json=payload)
        if not isinstance(result.get("order_id"), str) or not result["order_id"] or not isinstance(result.get("redirect_url"), str) or not result["redirect_url"].startswith("https://") or result.get("response_code") != 200:
            raise self.unexpected("POST")
        return {"order_id": result["order_id"], "redirect_url": result["redirect_url"], "status": "CREATED"}

    def get(self, order_id):
        return self.order_receipt(self.json("GET", self.base + "/api/pay/v1/orders/" + quote(order_id, safe=""), headers=self.headers()), "GET")

    def by_reference(self, reference):
        return self.order_receipt(self.json("GET", self.base + "/api/pay/v1/orders/reference/" + quote(reference, safe=""), headers=self.headers()), "GET")

    def cancel(self, order_id):
        return self.order_receipt(self.json("PUT", self.base + "/api/pay/v1/orders/" + quote(order_id, safe="") + "/cancel", headers=self.headers()), "PUT")

    def capture(self, order_id, amount_paise, reference):
        if type(amount_paise) is not int or not 1 <= amount_paise <= 100000:
            raise ProviderError("Invalid capture amount.")
        return self.order_receipt(self.json("PUT", self.base + "/api/pay/v1/orders/" + quote(order_id, safe="") + "/capture", headers=self.headers(),
                         json={"merchant_capture_reference": reference, "capture_amount": {"value": amount_paise, "currency": "INR"}}), "PUT")


class WhatsApp(Provider):
    keys = ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_API_VERSION", "GRITFIT_TEST_PHONE")
    allowed_templates = {"stake_confirmation", "window_reminder", "soft_nudge", "voice_heads_up", "release_confirmation", "weekly_summary"}

    @staticmethod
    def valid_signature(body, signature, secret):
        expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return bool(secret) and hmac.compare_digest(expected, signature or "")

    def send_template(self, to, template, variables, language="en"):
        if to != self.config.get("GRITFIT_TEST_PHONE"):
            raise ProviderError("Only the server-configured pilot recipient can receive test messages.")
        if template not in self.allowed_templates:
            raise ProviderError("Only allowed, approved message templates can be used.")
        self.enabled()
        version = self.config["WHATSAPP_API_VERSION"]
        if not version.startswith("v") or not version[1:].replace(".", "").isdigit():
            raise ProviderError("Configure the supported Meta Graph API version.")
        body = {"messaging_product": "whatsapp", "to": to, "type": "template", "template": {
            "name": template, "language": {"code": language}}}
        if variables:
            body["template"]["components"] = [{"type": "body", "parameters": [{"type": "text", "text": str(v)} for v in variables]}]
        result = self.json("POST", f"https://graph.facebook.com/{version}/{self.config['WHATSAPP_PHONE_NUMBER_ID']}/messages",
                         headers={"Authorization": "Bearer " + self.config["WHATSAPP_TOKEN"]}, json=body)
        messages = result.get("messages")
        if not isinstance(messages, list) or not messages or not isinstance(messages[0], dict) or not isinstance(messages[0].get("id"), str) or not messages[0]["id"]:
            raise self.unexpected("POST")
        status = messages[0].get("message_status", "accepted")
        if status not in {"accepted", "held_for_quality_assessment", "paused"}:
            raise self.unexpected("POST")
        return {"sid": messages[0]["id"], "status": status}


class Twilio(Provider):
    keys = ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER", "GRITFIT_TEST_PHONE")

    def send_sms(self, to, text, callback_url):
        if to != self.config.get("GRITFIT_TEST_PHONE") or not callback_url.startswith("https://"):
            raise ProviderError("SMS requires the configured pilot recipient and an HTTPS callback.")
        if not isinstance(text, str) or not 1 <= len(text) <= 480:
            raise ProviderError("SMS must contain 1–480 characters.")
        sid = self.config.get("TWILIO_ACCOUNT_SID", "")
        result = self.json("POST", f"https://api.twilio.com/2010-04-01/Accounts/{quote(sid, safe='')}/Messages.json",
                           auth=(sid, self.config.get("TWILIO_AUTH_TOKEN", "")),
                           data={"To": to, "From": self.config.get("TWILIO_FROM_NUMBER", ""),
                                 "Body": text, "StatusCallback": callback_url})
        if not re.fullmatch(r"SM[a-fA-F0-9]{32}", str(result.get("sid", ""))) or not result.get("status"):
            raise self.unexpected("POST")
        return {"sid": result["sid"], "status": result["status"]}

    def call(self, to, audio_url, callback_url, recording_callback_url=None):
        if to != self.config.get("GRITFIT_TEST_PHONE") or not audio_url.startswith("https://") or not callback_url.startswith("https://"):
            raise ProviderError("Calls require the configured pilot recipient and HTTPS media/callback URLs.")
        if recording_callback_url is not None and not recording_callback_url.startswith("https://"):
            raise ProviderError("Recording callbacks require a public HTTPS URL.")
        intro = ('<Response><Say>This is your Gritfit reminder. Here are your own words.</Say>'
                 '<Play>' + escape(audio_url) + '</Play>')
        if recording_callback_url:
            twiml = (intro + '<Say>Would you like to recommit? Your reply will be recorded with your consent.</Say>'
                     '<Record maxLength="30" timeout="5" transcribe="false" action="' + escape(callback_url, {'"': '&quot;'}) +
                     '" recordingStatusCallback="' + escape(recording_callback_url, {'"': '&quot;'}) +
                     '" recordingStatusCallbackEvent="completed" recordingStatusCallbackMethod="POST"/>'
                     '<Say>Your next step is waiting in Gritfit.</Say></Response>')
        else:
            twiml = (intro + '<Gather input="speech" timeout="5" action="' + escape(callback_url, {'"': '&quot;'}) +
                     '"><Say>Would you like to recommit?</Say></Gather></Response>')
        sid = self.config.get("TWILIO_ACCOUNT_SID", "")
        data = {"To": to, "From": self.config.get("TWILIO_FROM_NUMBER", ""), "Twiml": twiml,
                "StatusCallback": callback_url, "StatusCallbackEvent": "completed", "Timeout": "25"}
        result = self.json("POST", f"https://api.twilio.com/2010-04-01/Accounts/{quote(sid, safe='')}/Calls.json",
                         auth=(sid, self.config.get("TWILIO_AUTH_TOKEN", "")), data=data)
        if not isinstance(result.get("sid"), str) or not result["sid"] or not isinstance(result.get("status"), str) or not result["status"]:
            raise self.unexpected("POST")
        return {"sid": result["sid"], "status": result["status"]}

    def download_recording(self, recording_sid, max_bytes=2_000_000):
        if not re.fullmatch(r"RE[a-fA-F0-9]{32}", str(recording_sid or "")):
            raise ProviderError("Invalid Twilio recording identifier.")
        self.enabled()
        if not 1 <= int(max_bytes) <= 10_000_000:
            raise ProviderError("Recording download limit must be between 1 byte and 10 MB.")
        account = self.config.get("TWILIO_ACCOUNT_SID", "")
        url = f"https://api.twilio.com/2010-04-01/Accounts/{quote(account, safe='')}/Recordings/{quote(recording_sid, safe='')}.wav"
        content = bytearray()
        try:
            with self.client.stream("GET", url, auth=(account, self.config.get("TWILIO_AUTH_TOKEN", "")),
                                    timeout=15, follow_redirects=False) as response:
                response.raise_for_status()
                mime = response.headers.get("content-type", "").split(";", 1)[0].lower()
                if mime not in {"audio/wav", "audio/x-wav"}:
                    raise ProviderError("Twilio recording did not return WAV audio.")
                declared = response.headers.get("content-length")
                if declared and (not declared.isdigit() or int(declared) > max_bytes):
                    raise ProviderError("Twilio recording exceeds the configured size limit.")
                for chunk in response.iter_bytes():
                    if len(content) + len(chunk) > max_bytes:
                        raise ProviderError("Twilio recording exceeds the configured size limit.")
                    content.extend(chunk)
                if not content:
                    raise ProviderError("Twilio recording is empty.")
        except httpx.TimeoutException:
            raise ProviderError("Twilio recording download timed out.") from None
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code >= 500:
                raise ProviderError("Twilio recording service is unavailable.") from None
            raise ProviderError("Twilio recording is unavailable or rejected.") from None
        except httpx.HTTPError:
            raise ProviderError("Twilio recording download failed.") from None
        return bytes(content), mime

    def delete_recording(self, recording_sid):
        if not re.fullmatch(r"RE[a-fA-F0-9]{32}", str(recording_sid or "")):
            raise ProviderError("Invalid Twilio recording identifier.")
        account = self.config.get("TWILIO_ACCOUNT_SID", "")
        self.request("DELETE", f"https://api.twilio.com/2010-04-01/Accounts/{quote(account, safe='')}/Recordings/{quote(recording_sid, safe='')}.json",
                     auth=(account, self.config.get("TWILIO_AUTH_TOKEN", "")))
        return {"status": "deleted"}

    @staticmethod
    def valid_signature(url, form, signature, secret):
        value = url
        for key in sorted(form):
            if hasattr(form, "getall"):
                values = form.getall(key)
            elif hasattr(form, "getlist"):
                values = form.getlist(key)
            else:
                item = form[key]
                values = item if isinstance(item, (list, tuple)) else [item]
            value += "".join(key + item for item in sorted(set(str(v) for v in values)))
        expected = base64.b64encode(hmac.new(secret.encode(), value.encode(), hashlib.sha1).digest()).decode()
        return bool(secret) and hmac.compare_digest(expected, signature or "")


class Ollama(Provider):
    def reply(self, messages):
        model = self.config.get("OLLAMA_MODEL")
        if not model:
            raise ProviderError("No local Ollama model is configured.")
        # Fixed loopback target prevents untrusted API callers selecting an SSRF URL.
        try:
            r = self.client.post("http://127.0.0.1:11434/api/chat", json={"model": model, "messages": messages, "stream": False}, timeout=30)
            r.raise_for_status()
            text = r.json()["message"]["content"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError()
            return text[:4000]
        except (httpx.HTTPError, ValueError, KeyError):
            raise ProviderError("Local model unavailable; use the deterministic coach fallback.") from None


class Claude(Provider):
    keys = ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL")

    def run(self, system, messages, tools, execute, max_iterations=6):
        history = list(messages)
        for _ in range(max_iterations):
            response = self.json("POST", "https://api.anthropic.com/v1/messages", headers={
                "x-api-key": self.config.get("ANTHROPIC_API_KEY", ""), "anthropic-version": "2023-06-01"}, json={
                    "model": self.config.get("ANTHROPIC_MODEL", ""), "max_tokens": 1024,
                    "system": system, "messages": history, "tools": tools})
            content = response.get("content", [])
            calls = [c for c in content if c.get("type") == "tool_use"]
            if not calls:
                return "\n".join(c.get("text", "") for c in content if c.get("type") == "text")
            history.append({"role": "assistant", "content": content})
            results = []
            for call in calls:
                try:
                    value = execute(call["name"], call.get("input", {}))
                    result = {"type": "tool_result", "tool_use_id": call["id"], "content": str(value)}
                except (ProviderError, ValueError) as exc:
                    result = {"type": "tool_result", "tool_use_id": call["id"], "content": str(exc), "is_error": True}
                results.append(result)
            history.append({"role": "user", "content": results})
        raise ProviderError("Agent tool loop stopped at its iteration limit. Use a soft nudge only.")


def provider_status(config=None):
    config = os.environ if config is None else config
    external = not free_only(config) and config.get("GRITFIT_ENABLE_EXTERNAL", "").lower() == "true"
    specs = [
        ("gnani", "Gnani Vachana", Gnani.keys, "Voice cloning, speech synthesis and transcription adapter."),
        ("pinelabs", "Pine Labs · UAT", PineLabs.keys + ("PINELABS_WEBHOOK_SECRET",), "Sandbox pre-authorizations and signed status reconciliation."),
        ("whatsapp", "WhatsApp Cloud", WhatsApp.keys, "Approved templates, signed inbound webhooks and deduplication."),
        ("twilio", "Twilio Voice", Twilio.keys, "Outbound reminder calls and signed call-result callbacks."),
        ("claude", "Claude agent", Claude.keys, "Bounded tool-use loop; actions remain guarded by the backend."),
        ("ollama", "Ollama · local AI", ("OLLAMA_MODEL",), "Optional model running on your computer. No paid API key."),
    ]
    result = []
    for id, name, keys, desc in specs:
        configured = all(bool(config.get(k)) for k in keys)
        if id == "pinelabs" and not PineLabs.webhook_secret_is_valid(config.get("PINELABS_WEBHOOK_SECRET", "")):
            configured = False
        result.append({"id": id, "name": name, "description": desc, "configured": configured,
                       "enabled": bool(config.get("OLLAMA_MODEL")) if id == "ollama" else external and configured,
                       "required_variables": list(keys)})
    return result
