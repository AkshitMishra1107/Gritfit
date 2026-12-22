"""Isolated FREE local voice worker; no server credentials or inference API.

Install requirements-voice.txt in a separate Python 3.11 environment. Explicit
setup: python scripts/local_voice_worker.py --prepare --language en --allow-download
Runtime: this script is launched by backend.local_voice with a temporary request.
"""
import argparse
import contextlib
import gc
import json
import os
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent.parent


class VoiceJobError(Exception):
    def __init__(self, code):
        self.code = code


def phrase_matches(transcript, expected):
    normalize = lambda value: " ".join(re.sub(r"[^a-z ]", " ", value.lower()).split())
    return (" " + normalize(expected) + " ") in (" " + normalize(transcript) + " ")


def _cache():
    return Path(os.environ.get("GRITFIT_LOCAL_VOICE_CACHE") or ROOT / ".voice-models").resolve()


def _offline_environment(allow_download):
    cache = _cache()
    os.environ.update({"HF_HOME": str(cache / "huggingface"), "HF_HUB_CACHE": str(cache / "huggingface" / "hub"),
                       "HF_HUB_OFFLINE": "0" if allow_download else "1", "TRANSFORMERS_OFFLINE": "0" if allow_download else "1",
                       "HF_HUB_DISABLE_TELEMETRY": "1", "DO_NOT_TRACK": "1"})


def _recognizer(allow_download):
    from faster_whisper import WhisperModel
    return WhisperModel("tiny", device="cpu", compute_type="int8", cpu_threads=4,
                        download_root=str(_cache() / "whisper"), local_files_only=not allow_download)


def _tts(language):
    import torch
    # The original documented Chatterbox model supports CPU and CUDA. Keeping
    # the standard model API avoids requiring a cloud endpoint or vendor SDK.
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if language == "hi":
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        model = ChatterboxMultilingualTTS.from_pretrained(device=device)
    else:
        from chatterbox.tts import ChatterboxTTS
        model = ChatterboxTTS.from_pretrained(device=device)
    return model


def _ready(language):
    cache = _cache()
    cache.mkdir(parents=True, exist_ok=True)
    (cache / ("ready-" + language + ".json")).write_text(json.dumps({
        "engine": "chatterbox", "language": language, "prepared": True, "format": 1,
    }), encoding="utf-8")


def prepare(language, allow_download):
    recognizer = _recognizer(allow_download)
    del recognizer
    gc.collect()
    model = _tts(language)
    del model
    _ready(language)
    return {"ok": True, "prepared": True, "language": language}


def render(request_path, allow_download):
    import torchaudio
    request_path = Path(request_path).resolve()
    if not request_path.is_file() or request_path.stat().st_size > 12000:
        raise VoiceJobError("invalid_request")
    payload = json.loads(request_path.read_text(encoding="utf-8"))
    reason = payload.get("reason")
    phrase = payload.get("ownership_phrase", "")
    language = payload.get("language")
    if (payload.get("owner_attested") is not True or not isinstance(reason, str)
            or not 8 <= len(reason) <= 1000 or reason != payload.get("expected_reason")
            or language not in {"en", "hi"}
            or not isinstance(phrase, str) or not re.fullmatch(r"my code is(?: [a-z]{3,20}){3}", phrase)):
        raise VoiceJobError("invalid_request")
    reference, output = Path(payload["reference"]).resolve(), Path(payload["output"]).resolve()
    if reference.parent != request_path.parent or output.parent != request_path.parent or not reference.is_file():
        raise VoiceJobError("invalid_request")
    recognizer = _recognizer(allow_download)
    # Never supply the expected phrase as a recognition prompt: that could bias
    # a weak/silent recording toward spuriously repeating the challenge.
    segments, _ = recognizer.transcribe(str(reference), language="en", beam_size=5,
                                       temperature=0, condition_on_previous_text=False, vad_filter=True)
    transcript = " ".join(segment.text for segment in segments)[:4000]
    if not phrase_matches(transcript, phrase):
        raise VoiceJobError("ownership_phrase_not_found")
    del recognizer
    gc.collect()
    model = _tts(language)
    kwargs = {"audio_prompt_path": str(reference)}
    if language == "hi":
        kwargs["language_id"] = "hi"
    wav = model.generate(reason, **kwargs)
    if wav.ndim != 2 or wav.shape[0] != 1 or not 0 < wav.shape[-1] / model.sr <= 90:
        raise VoiceJobError("generated_audio_limit")
    torchaudio.save(str(output), wav.detach().cpu(), model.sr, encoding="PCM_S", bits_per_sample=16)
    if not 44 < output.stat().st_size <= 8 * 1024 * 1024:
        output.unlink(missing_ok=True)
        raise VoiceJobError("generated_audio_limit")
    _ready(language)
    return {"ok": True, "ownership_verified": True, "engine": "chatterbox-local", "language": language}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Prepare or run local Gritfit voice models. No paid API is used.")
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--prepare", action="store_true")
    task.add_argument("--request")
    parser.add_argument("--language", choices=("en", "hi"), default="en")
    parser.add_argument("--allow-download", action="store_true", help="Explicitly allow downloading free public model weights during setup.")
    args = parser.parse_args(argv)
    allow = args.allow_download or os.environ.get("GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD", "").lower() == "true"
    _offline_environment(allow)
    try:
        # Third-party progress output must not expose recorded words, embeddings
        # or paths in the API. The sole stdout result is a small, stable status.
        with open(os.devnull, "w", encoding="utf-8") as quiet:
            with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                result = prepare(args.language, allow) if args.prepare else render(args.request, allow)
    except ImportError:
        result = {"ok": False, "code": "missing_dependencies"}
    except VoiceJobError as exc:
        result = {"ok": False, "code": exc.code}
    except Exception:
        result = {"ok": False, "code": "local_models_unavailable"}
    print(json.dumps(result))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
