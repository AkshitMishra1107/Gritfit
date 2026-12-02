import io
import math
import shutil
import struct
import subprocess
import unittest
import wave
from unittest.mock import patch

from backend.audio import normalize_for_gnani
from backend.providers import ProviderError


FFMPEG = shutil.which("ffmpeg")


class AudioNormalization(unittest.TestCase):
    def test_documented_formats_under_upload_limit_pass_through(self):
        for mime in ("audio/wav", "audio/ogg", "audio/mp4", "audio/m4a", "audio/mpeg", "audio/flac", "audio/aac"):
            with self.subTest(mime=mime):
                original = b"recorded bytes"
                self.assertEqual(normalize_for_gnani(original, mime), (original, mime))

    def test_empty_oversize_and_unsupported_uploads_are_rejected(self):
        for audio, mime in ((b"", "audio/wav"), (b"x" * 2_000_001, "audio/webm"),
                            (b"recording", "application/octet-stream")):
            with self.subTest(size=len(audio), mime=mime), patch("backend.audio.shutil.which") as converter:
                with self.assertRaises(ProviderError):
                    normalize_for_gnani(audio, mime)
                converter.assert_not_called()

    def test_webm_without_ffmpeg_has_clear_setup_error(self):
        with patch("backend.audio.shutil.which", return_value=None):
            with self.assertRaises(ProviderError) as error:
                normalize_for_gnani(b"recording", "audio/webm")
        self.assertIn("ffmpeg", str(error.exception).lower())
        self.assertIn("webm", str(error.exception).lower())

    def test_conversion_timeout_is_bounded_and_hides_process_details(self):
        with patch("backend.audio.shutil.which", return_value="ffmpeg"), patch("backend.audio.subprocess.run", side_effect=subprocess.TimeoutExpired("private-path", 20)) as run:
            with self.assertRaises(ProviderError) as error:
                normalize_for_gnani(b"recording", "audio/webm")
        self.assertEqual(run.call_args.kwargs["timeout"], 20)
        self.assertFalse(run.call_args.kwargs.get("shell", False))
        self.assertIsInstance(run.call_args.args[0], list)
        self.assertNotIn("private-path", str(error.exception))

    def test_converter_failure_is_safe_and_does_not_leak_stderr(self):
        with patch("backend.audio.shutil.which", return_value="ffmpeg"), patch("backend.audio.subprocess.run", side_effect=subprocess.CalledProcessError(1, ["ffmpeg"], stderr=b"private details")):
            with self.assertRaises(ProviderError) as error:
                normalize_for_gnani(b"recording", "audio/webm")
        self.assertNotIn("private details", str(error.exception))

    @staticmethod
    def webm_recording(seconds):
        original = io.BytesIO()
        frames = b"".join(struct.pack("<h", int(1000 * math.sin(2 * math.pi * 440 * n / 16000))) for n in range(seconds * 16000))
        with wave.open(original, "wb") as recording:
            recording.setnchannels(1)
            recording.setsampwidth(2)
            recording.setframerate(16000)
            recording.writeframes(frames)
        result = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-i", "pipe:0", "-c:a", "libopus", "-f", "webm", "pipe:1"],
                                input=original.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=True)
        return result.stdout

    @unittest.skipUnless(FFMPEG, "ffmpeg is not installed")
    def test_actual_browser_webm_converts_to_mono_16khz_wav(self):
        audio, mime = normalize_for_gnani(self.webm_recording(1), "audio/webm;codecs=opus")
        self.assertEqual(mime, "audio/wav")
        with wave.open(io.BytesIO(audio), "rb") as recording:
            self.assertEqual((recording.getnchannels(), recording.getframerate(), recording.getsampwidth()), (1, 16000, 2))
            self.assertEqual(recording.getnframes(), 16000)
            self.assertGreater(max(recording.readframes(16000)), 0)

    @unittest.skipUnless(FFMPEG, "ffmpeg is not installed")
    def test_actual_webm_conversion_is_limited_to_30_seconds(self):
        audio, mime = normalize_for_gnani(self.webm_recording(31), "audio/webm")
        self.assertEqual(mime, "audio/wav")
        self.assertLessEqual(len(audio), 960_044)
        with wave.open(io.BytesIO(audio), "rb") as recording:
            self.assertEqual(recording.getnframes(), 30 * 16000)


if __name__ == "__main__":
    unittest.main()
