"""Local voice boundaries, using real subprocesses and simulated model output."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wave

from backend import local_voice
from scripts import local_voice_worker as worker


REASON = "I want more energy for the people I love."
PHRASE = "my code is river sunrise garden"


def wav_audio(seconds=6, rate=16000, channels=1):
    output = io.BytesIO()
    with wave.open(output, "wb") as clip:
        clip.setnchannels(channels)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes(b"\0\0" * int(seconds * rate) * channels)
    return output.getvalue()


class LocalVoiceBoundary(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.config = {"GRITFIT_LOCAL_VOICE_PYTHON": sys.executable,
                       "GRITFIT_LOCAL_VOICE_CACHE": str(self.root / "cache")}
        self.audio = wav_audio()

    def clone(self, **values):
        arguments = {"audio": self.audio, "mime": "audio/wav", "reason": REASON,
                     "expected_reason": REASON, "ownership_phrase": PHRASE,
                     "owner_attested": True, "config": self.config}
        arguments.update(values)
        return local_voice.clone_reason(**arguments)

    def simulated_result(self, command, **kwargs):
        request = Path(command[-1])
        self.job_path = request.parent
        payload = json.loads(request.read_text(encoding="utf-8"))
        Path(payload["output"]).write_bytes(wav_audio(2))
        return SimpleNamespace(returncode=0, stdout=b'{"ok":true,"ownership_verified":true}')

    def test_consent_saved_reason_and_challenge_are_required_before_inference(self):
        attempts = ({"owner_attested": False}, {"owner_attested": "true"},
                    {"reason": "These words were never saved."}, {"ownership_phrase": ""},
                    {"ownership_phrase": "my code is river sunrise garden extra"},
                    {"language": "fr"}, {"audio": b""}, {"audio": b"x" * 2_000_001})
        with patch("backend.local_voice.subprocess.run") as run:
            for arguments in attempts:
                with self.subTest(arguments=list(arguments)):
                    with self.assertRaises(local_voice.LocalVoiceError):
                        self.clone(**arguments)
            run.assert_not_called()

    def test_missing_interpreter_does_not_attempt_a_model_download(self):
        with patch("backend.local_voice.subprocess.run") as run:
            with self.assertRaisesRegex(local_voice.LocalVoiceError, "separate free local voice"):
                self.clone(config={})
            run.assert_not_called()

    def test_worker_timeout_hides_private_details_and_releases_inference_slot(self):
        with patch("backend.local_voice.subprocess.run", side_effect=subprocess.TimeoutExpired("private-path-and-reason", 30)):
            with self.assertRaises(local_voice.LocalVoiceError) as error:
                self.clone()
        self.assertNotIn("private-path-and-reason", str(error.exception))
        with patch("backend.local_voice.subprocess.run", side_effect=self.simulated_result):
            self.assertEqual(self.clone(), wav_audio(2))
        self.assertFalse(self.job_path.exists())

    def test_malformed_worker_results_fail_closed(self):
        for output in (b"[]", b"null", b'"text"', b"not JSON", b"x" * 4097,
                       b'{"ok":true,"ownership_verified":false}'):
            with self.subTest(output=output[:60]), patch("backend.local_voice.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=output)):
                with self.assertRaises(local_voice.LocalVoiceError):
                    self.clone()

    def test_worker_failure_and_missing_output_cannot_be_reported_as_a_clone(self):
        for code in ("missing_dependencies", "ownership_phrase_not_found", "local_models_unavailable"):
            result = SimpleNamespace(returncode=1, stdout=json.dumps({"ok": False, "code": code}).encode())
            with self.subTest(code=code), patch("backend.local_voice.subprocess.run", return_value=result):
                with self.assertRaises(local_voice.LocalVoiceError):
                    self.clone()
        with patch("backend.local_voice.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=b'{"ok":true,"ownership_verified":true}')):
            with self.assertRaisesRegex(local_voice.LocalVoiceError, "no valid bounded WAV"):
                self.clone()

    def test_invalid_or_overlong_model_audio_is_rejected_and_deleted(self):
        for rendered in (b"not audio" * 20, wav_audio(91, rate=8000), wav_audio(1, channels=2)):
            def generate(command, **kwargs):
                request = Path(command[-1]); self.job_path = request.parent
                payload = json.loads(request.read_text(encoding="utf-8"))
                Path(payload["output"]).write_bytes(rendered)
                return SimpleNamespace(returncode=0, stdout=b'{"ok":true,"ownership_verified":true}')
            with self.subTest(size=len(rendered)), patch("backend.local_voice.subprocess.run", side_effect=generate):
                with self.assertRaises(local_voice.LocalVoiceError):
                    self.clone()
            self.assertFalse(self.job_path.exists())

    def test_a_busy_model_is_not_started_twice(self):
        self.assertTrue(local_voice._inference.acquire(blocking=False))
        try:
            with patch("backend.local_voice.subprocess.run") as run:
                with self.assertRaisesRegex(local_voice.LocalVoiceError, "Another local voice job"):
                    self.clone()
                run.assert_not_called()
        finally:
            local_voice._inference.release()

    def test_real_child_transport_is_offline_credential_isolated_and_removes_audio(self):
        # This is a stdlib-only transport fixture, not a simulated claim that a
        # Chatterbox model or real voice has been tested.
        fixture = self.root / "fake_worker.py"
        audit_path = self.root / "job-path.txt"
        fixture.write_text(
            "import json, os, pathlib, sys\n"
            "request = pathlib.Path(sys.argv[-1])\n"
            "payload = json.loads(request.read_text(encoding='utf-8'))\n"
            "assert payload['reason'] == payload['expected_reason']\n"
            "assert payload['owner_attested'] is True\n"
            "assert os.environ['HF_HUB_OFFLINE'] == '1'\n"
            "assert os.environ['TRANSFORMERS_OFFLINE'] == '1'\n"
            "assert 'AWS_ACCESS_KEY_ID' not in os.environ\n"
            "assert 'AZURE_OPENAI_KEY' not in os.environ\n"
            "assert 'HF_TOKEN' not in os.environ\n"
            "assert 'GRITFIT_STORAGE_KEY' not in os.environ\n"
            "assert 'HTTPS_PROXY' not in os.environ\n"
            "pathlib.Path(payload['output']).write_bytes(pathlib.Path(payload['reference']).read_bytes())\n"
            + "pathlib.Path(" + repr(str(audit_path)) + ").write_text(str(request.parent))\n"
            "print(json.dumps({'ok': True, 'ownership_verified': True}))\n", encoding="utf-8")
        with patch("backend.local_voice.WORKER", fixture), patch.dict(os.environ, {
                "AWS_ACCESS_KEY_ID": "fake-private-key", "AZURE_OPENAI_KEY": "fake-private-key",
                "HF_TOKEN": "fake-private-token", "GRITFIT_STORAGE_KEY": "fake-storage-key",
                "HTTPS_PROXY": "http://private-proxy.example"}):
            self.assertEqual(self.clone(), self.audio)
        self.assertFalse(Path(audit_path.read_text()).exists())

    def test_cache_readiness_handles_corruption_without_claiming_live_inference(self):
        cache = self.root / "cache"; cache.mkdir()
        marker = cache / "ready-en.json"
        for invalid in ("[]", "null", "not json"):
            marker.write_text(invalid, encoding="utf-8")
            with patch("backend.local_voice.shutil.which", return_value="ffmpeg"):
                self.assertFalse(local_voice.local_voice_status(self.config)["models_ready"])
        marker.write_text(json.dumps({"engine": "chatterbox", "language": "en", "prepared": True}), encoding="utf-8")
        with patch("backend.local_voice.shutil.which", return_value="ffmpeg"):
            status = local_voice.local_voice_status(self.config)
        self.assertTrue(status["models_ready"])
        self.assertFalse(status["paid_api"])
        self.assertEqual(status["readiness"], "prepared-cache-not-live-inference")

    def test_converter_is_local_bounded_and_cannot_read_other_protocols(self):
        pcm = b"\0\0" * 24000 * 6
        with patch("backend.local_voice.shutil.which", return_value="ffmpeg"), patch("backend.local_voice.subprocess.run", return_value=SimpleNamespace(stdout=pcm)) as run:
            converted = local_voice._reference_wav(b"recorded browser audio", "audio/webm;codecs=opus")
        args = run.call_args.args[0]
        self.assertEqual(args[args.index("-protocol_whitelist") + 1], "pipe")
        self.assertEqual(run.call_args.kwargs["timeout"], 20)
        self.assertFalse(run.call_args.kwargs["shell"])
        self.assertEqual(local_voice._wav_duration(converted), 6)

    def test_android_amr_recording_uses_the_explicit_local_decoder(self):
        pcm = b"\0\0" * 24000 * 6
        with patch("backend.local_voice.shutil.which", return_value="ffmpeg"), patch("backend.local_voice.subprocess.run", return_value=SimpleNamespace(stdout=pcm)) as run:
            converted = local_voice._reference_wav(b"Android AMR recording", "audio/amr")
        args = run.call_args.args[0]
        self.assertEqual(args[args.index("-f") + 1], "amr")
        self.assertEqual(local_voice._wav_duration(converted), 6)

    def test_inherited_download_switch_cannot_override_offline_runtime_config(self):
        with patch.dict(os.environ, {"HF_HUB_OFFLINE": "0", "GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD": "true"}):
            env = local_voice._worker_environment(self.config)
        self.assertEqual(env["HF_HUB_OFFLINE"], "1")
        self.assertEqual(env["TRANSFORMERS_OFFLINE"], "1")
        self.assertEqual(env["GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD"], "false")
        allowed = local_voice._worker_environment({**self.config, "GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD": "true"})
        self.assertEqual(allowed["HF_HUB_OFFLINE"], "0")


class LocalVoiceWorker(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.reference = self.root / "reference.wav"; self.reference.write_bytes(wav_audio())
        self.output = self.root / "result.wav"
        self.request = self.root / "request.json"
        self.payload = {"reason": REASON, "expected_reason": REASON, "owner_attested": True,
                        "ownership_phrase": PHRASE, "language": "en",
                        "reference": str(self.reference), "output": str(self.output)}

    def write_request(self):
        self.request.write_text(json.dumps(self.payload), encoding="utf-8")

    def test_phrase_requires_all_words_in_order_with_word_boundaries(self):
        self.assertTrue(worker.phrase_matches("My code is: river, sunrise, garden. I want energy.", PHRASE))
        for transcript in ("", "my code is river garden sunrise", "my code is river sunrise gardens",
                           "my code is river sunrise", "my code river sunrise garden"):
            with self.subTest(transcript=transcript):
                self.assertFalse(worker.phrase_matches(transcript, PHRASE))

    def test_missing_spoken_phrase_never_runs_synthesis_or_prompts_stt_with_phrase(self):
        self.write_request()
        recognizer = SimpleNamespace(transcribe=lambda *args, **kwargs: self.transcription(kwargs))
        def transcript(kwargs):
            self.assertNotIn("initial_prompt", kwargs)
            self.assertNotIn("hotwords", kwargs)
            self.assertTrue(kwargs["vad_filter"])
            return ([SimpleNamespace(text="The ownership words were never spoken")], None)
        self.transcription = transcript
        with patch.dict(sys.modules, {"torchaudio": SimpleNamespace()}), patch.object(worker, "_recognizer", return_value=recognizer), patch.object(worker, "_tts") as tts:
            with self.assertRaises(worker.VoiceJobError) as error:
                worker.render(self.request, False)
            self.assertEqual(error.exception.code, "ownership_phrase_not_found")
            tts.assert_not_called()

    def test_wrong_reason_consent_or_paths_are_rejected_before_reading_audio(self):
        for mutation in ({"expected_reason": "different words"}, {"owner_attested": False},
                         {"reference": str(self.root.parent / "someone-else.wav")}, {"language": "fr"}):
            payload = dict(self.payload); payload.update(mutation)
            self.request.write_text(json.dumps(payload), encoding="utf-8")
            with self.subTest(mutation=mutation), patch.dict(sys.modules, {"torchaudio": SimpleNamespace()}), patch.object(worker, "_recognizer") as recognizer:
                with self.assertRaises(worker.VoiceJobError) as error:
                    worker.render(self.request, False)
                self.assertEqual(error.exception.code, "invalid_request")
                recognizer.assert_not_called()

    def test_synthesis_speaks_only_saved_reason_after_phrase_check(self):
        self.write_request()
        self.generated = None
        class Tensor:
            ndim = 2
            shape = (1, 16000)
            def detach(self): return self
            def cpu(self): return self
        def generate(reason, **kwargs):
            self.assertEqual(reason, REASON)
            self.assertEqual(set(kwargs), {"audio_prompt_path"})
            self.assertEqual(Path(kwargs["audio_prompt_path"]), self.reference)
            self.generated = True
            return Tensor()
        model = SimpleNamespace(sr=16000, generate=generate)
        recognizer = SimpleNamespace(transcribe=lambda *args, **kwargs: ([SimpleNamespace(text=PHRASE)], None))
        save = lambda path, audio, rate, **kwargs: Path(path).write_bytes(wav_audio(1))
        with patch.dict(sys.modules, {"torchaudio": SimpleNamespace(save=save)}), patch.object(worker, "_recognizer", return_value=recognizer), patch.object(worker, "_tts", return_value=model), patch.object(worker, "_ready"):
            response = worker.render(self.request, False)
        self.assertTrue(self.generated)
        self.assertTrue(response["ownership_verified"])
        self.assertEqual(local_voice._wav_duration(self.output.read_bytes(), generated=True), 1)

    def test_cli_hides_model_output_and_exception_details(self):
        for exception, code in ((ImportError("secret-path"), "missing_dependencies"),
                                (worker.VoiceJobError("ownership_phrase_not_found"), "ownership_phrase_not_found"),
                                (RuntimeError("private-recording-text"), "local_models_unavailable")):
            stdout = io.StringIO()
            with self.subTest(code=code), patch.object(worker, "prepare", side_effect=exception), patch.object(worker, "_offline_environment"), contextlib.redirect_stdout(stdout):
                result = worker.main(["--prepare"])
            self.assertEqual(result, 1)
            self.assertEqual(json.loads(stdout.getvalue()), {"ok": False, "code": code})

