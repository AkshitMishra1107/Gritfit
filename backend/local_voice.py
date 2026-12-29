"""Consent-gated, self-hosted voice cloning without a paid inference API.

Heavy ML dependencies live in an optional separate Python environment. The
worker checks the spoken ownership phrase locally, then synthesizes only the
account's exact saved reason. Inference is offline unless the operator has
explicitly enabled downloading public model weights during setup.
"""
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import wave


ROOT = Path(__file__).resolve().parent.parent
WORKER = ROOT / "scripts" / "local_voice_worker.py"
MAX_SAMPLE_BYTES = 2_000_000
MAX_WAV_BYTES = 8 * 1024 * 1024
MAX_GENERATED_SECONDS = 90
_inference = threading.BoundedSemaphore(1)
_FORMATS = {
    "audio/webm": "matroska", "audio/ogg": "ogg", "audio/wav": "wav", "audio/x-wav": "wav",
    "audio/mp4": "mov", "audio/3gpp": "mov", "audio/m4a": "mov", "audio/x-m4a": "mov", "audio/mpeg": "mp3",
    "audio/mp3": "mp3", "audio/flac": "flac", "audio/aac": "aac", "audio/amr": "amr",
}


class LocalVoiceError(ValueError):
    pass


def _cache(config):
    return Path(config.get("GRITFIT_LOCAL_VOICE_CACHE") or ROOT / ".voice-models").expanduser().resolve()


def _interpreter(config):
    value = str(config.get("GRITFIT_LOCAL_VOICE_PYTHON", "")).strip()
    if not value:
        return None
    path = Path(value).expanduser()
    # This is server-side configuration, never a URL/path supplied by a person
    # using the web app. Requiring an absolute existing Python executable avoids
    # accidental shell commands or PATH-based executable selection.
    return path.resolve() if path.is_absolute() and path.is_file() and path.name.lower().startswith("python") else None


def local_voice_status(config=None):
    settings = os.environ if config is None else config
    python = _interpreter(settings)
    cache = _cache(settings)
    languages = []
    for language, locale in (("en", "en-IN"), ("hi", "hi-IN")):
        marker = cache / ("ready-" + language + ".json")
        try:
            data = json.loads(marker.read_text(encoding="utf-8")) if marker.stat().st_size <= 2048 else {}
            if isinstance(data, dict) and data.get("engine") == "chatterbox" and data.get("language") == language and data.get("prepared") is True:
                languages.append(locale)
        except (OSError, ValueError):
            pass
    converter = bool(shutil.which("ffmpeg"))
    return {
        "engine": "chatterbox-local", "paid_api": False,
        "configured": bool(python) and converter, "interpreter_configured": bool(python),
        "converter_available": converter, "models_ready": bool(languages), "languages_ready": languages,
        "readiness": "prepared-cache-not-live-inference" if languages else "setup-required",
        "downloads_allowed": str(settings.get("GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD", "")).lower() == "true",
        "ownership_check": "local-spoken-challenge", "max_generated_seconds": MAX_GENERATED_SECONDS,
    }


def _wav_duration(audio, *, generated=False):
    try:
        with wave.open(io.BytesIO(audio), "rb") as clip:
            if (clip.getnchannels() != 1 or clip.getsampwidth() != 2
                    or not 8000 <= clip.getframerate() <= 48000):
                raise ValueError()
            frames = clip.getnframes()
            if len(clip.readframes(frames)) != frames * 2:
                raise ValueError()
            duration = frames / clip.getframerate()
            if generated:
                if not 0 < duration <= MAX_GENERATED_SECONDS:
                    raise ValueError()
            elif not 5 <= duration <= 30:
                raise LocalVoiceError("Record 5–30 seconds of your own voice, including the ownership phrase.")
            return duration
    except LocalVoiceError:
        raise
    except (wave.Error, EOFError, ValueError, ZeroDivisionError):
        raise LocalVoiceError("Local voice processing returned invalid audio. You can still replay your original recording.") from None


def _reference_wav(audio, mime):
    media_type = mime.partition(";")[0].strip().lower()
    if media_type not in _FORMATS:
        raise LocalVoiceError("Use a supported browser audio recording for local cloning.")
    if media_type in {"audio/wav", "audio/x-wav"}:
        try:
            _wav_duration(audio)
            return audio
        except LocalVoiceError:
            # Other valid WAV sample rates/channel layouts go through the same
            # bounded converter as compressed browser audio.
            pass
    converter = shutil.which("ffmpeg")
    if not converter:
        raise LocalVoiceError("Install the free FFmpeg audio converter on the server, or record mono PCM WAV audio.")
    command = [converter, "-hide_banner", "-loglevel", "error", "-nostdin",
               "-protocol_whitelist", "pipe", "-f", _FORMATS[media_type], "-i", "pipe:0",
               "-map", "0:a:0", "-vn", "-sn", "-dn", "-t", "30", "-ac", "1",
               "-ar", "24000", "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"]
    try:
        result = subprocess.run(command, input=audio, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=20, check=True, shell=False)
    except subprocess.TimeoutExpired:
        raise LocalVoiceError("Local audio conversion timed out. Try a shorter recording.") from None
    except (OSError, subprocess.CalledProcessError):
        raise LocalVoiceError("The recording could not be decoded locally. Re-record your reason and ownership phrase.") from None
    pcm = result.stdout
    if not pcm or len(pcm) % 2 or len(pcm) > 30 * 24000 * 2:
        raise LocalVoiceError("The recording could not be decoded within the local audio limit.")
    output = io.BytesIO()
    with wave.open(output, "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(24000)
        clip.writeframes(pcm)
    result = output.getvalue()
    _wav_duration(result)
    return result


def _worker_environment(config):
    # The model worker needs OS/Python runtime settings, not payment, messaging,
    # cloud or other inherited credentials. Ignore provider/tunnel configuration.
    runtime_keys = {
        "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR",
        "HOME", "HOMEDRIVE", "HOMEPATH", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
        "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "COMMONPROGRAMFILES",
        "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER",
        "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH", "CUDA_PATH", "CUDA_HOME", "CUDA_VISIBLE_DEVICES",
        "OMP_NUM_THREADS", "MKL_NUM_THREADS", "LANG", "LC_ALL", "TZ",
        "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE",
    }
    env = {key: value for key, value in os.environ.items() if key.upper() in runtime_keys}
    cache = _cache(config)
    allow = str(config.get("GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD", "")).lower() == "true"
    env.update({"HF_HOME": str(cache / "huggingface"), "HF_HUB_CACHE": str(cache / "huggingface" / "hub"),
                "GRITFIT_LOCAL_VOICE_CACHE": str(cache), "HF_HUB_OFFLINE": "0" if allow else "1",
                "TRANSFORMERS_OFFLINE": "0" if allow else "1", "HF_HUB_DISABLE_TELEMETRY": "1",
                "DO_NOT_TRACK": "1", "GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD": "true" if allow else "false"})
    return env


def clone_reason(audio, mime, reason, expected_reason, *, language="en-IN", ownership_phrase,
                 owner_attested=False, config=None):
    settings = os.environ if config is None else config
    if owner_attested is not True:
        raise LocalVoiceError("Confirm that this is your own voice before creating a local clone.")
    if not isinstance(reason, str) or not 8 <= len(reason) <= 1000 or reason != expected_reason:
        raise LocalVoiceError("Local synthesis may speak only your exact saved reason.")
    if language not in {"en-IN", "hi-IN", "en", "hi"}:
        raise LocalVoiceError("Local voice cloning supports English and Hindi.")
    if not isinstance(ownership_phrase, str) or not re.fullmatch(r"my code is(?: [a-z]{3,20}){3}", ownership_phrase):
        raise LocalVoiceError("Re-record your reason with a fresh ownership phrase before cloning locally.")
    if not isinstance(audio, bytes) or not 100 <= len(audio) <= MAX_SAMPLE_BYTES or not isinstance(mime, str):
        raise LocalVoiceError("Your original voice recording must be between 100 bytes and 2 MB.")
    python = _interpreter(settings)
    if not python:
        raise LocalVoiceError("Set up the separate free local voice environment first. Your original recording remains available.")
    try:
        timeout = max(30, min(int(settings.get("GRITFIT_LOCAL_VOICE_TIMEOUT", "900")), 1800))
    except (ValueError, TypeError):
        timeout = 900
    if not _inference.acquire(blocking=False):
        raise LocalVoiceError("Another local voice job is running. Try again when it finishes.")
    try:
        reference = _reference_wav(audio, mime)
        with tempfile.TemporaryDirectory(prefix="gritfit-local-voice-") as folder:
            directory = Path(folder)
            source, output, request = directory / "reference.wav", directory / "result.wav", directory / "request.json"
            source.write_bytes(reference)
            request.write_text(json.dumps({"reason": reason, "expected_reason": expected_reason,
                                          "ownership_phrase": ownership_phrase, "owner_attested": True,
                                          "language": language.partition("-")[0], "reference": str(source),
                                          "output": str(output)}, ensure_ascii=False), encoding="utf-8")
            try:
                completed = subprocess.run([str(python), str(WORKER), "--request", str(request)],
                                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, shell=False,
                                           timeout=timeout, check=False, env=_worker_environment(settings))
            except subprocess.TimeoutExpired:
                raise LocalVoiceError("Local cloning timed out. CPU generation can be slow; your original recording remains available.") from None
            except OSError:
                raise LocalVoiceError("The local voice interpreter could not start. Check the separate voice installation.") from None
            try:
                result = json.loads(completed.stdout) if len(completed.stdout) <= 4096 else {}
            except (ValueError, UnicodeDecodeError):
                result = {}
            if not isinstance(result, dict):
                result = {}
            if completed.returncode != 0 or result.get("ok") is not True:
                if result.get("code") == "ownership_phrase_not_found":
                    raise LocalVoiceError("The ownership phrase was not heard clearly. Re-record your own reason and phrase, then try again.")
                if result.get("code") == "missing_dependencies":
                    raise LocalVoiceError("Install requirements-voice.txt in the separate voice environment before cloning.")
                raise LocalVoiceError("Local models are unavailable or generation failed. Finish the free voice setup; your original recording remains available.")
            if result.get("ownership_verified") is not True:
                raise LocalVoiceError("The local ownership phrase check did not pass. No clone was saved.")
            if not output.is_file() or not 44 < output.stat().st_size <= MAX_WAV_BYTES:
                raise LocalVoiceError("Local synthesis returned no valid bounded WAV recording.")
            rendered = output.read_bytes()
            _wav_duration(rendered, generated=True)
            return rendered
    finally:
        _inference.release()
