"""Free, bounded browser-audio preparation for Gnani's documented formats."""
import io
import shutil
import subprocess
import wave

from .providers import ProviderError


MAX_UPLOAD_BYTES = 2_000_000
MAX_PCM_BYTES = 30 * 16_000 * 2
PASSTHROUGH_MIMES = {
    "audio/wav", "audio/ogg", "audio/mp4", "audio/m4a", "audio/mpeg",
    "audio/mp3", "audio/flac", "audio/aac", "audio/x-wav", "audio/x-m4a",
}


def normalize_for_gnani(audio: bytes, mime: str) -> tuple[bytes, str]:
    """Pass documented formats through or decode WebM to at most 30 seconds.

    The converter uses local stdin/stdout only, a fixed audio track, mono 16 kHz
    PCM, a 20-second process timeout and a bounded WAV result. No provider call
    or temporary recording file is created here.
    """
    if not isinstance(audio, bytes) or not 0 < len(audio) <= MAX_UPLOAD_BYTES:
        raise ProviderError("Audio must be nonempty and no larger than 2 MB.")
    if not isinstance(mime, str):
        raise ProviderError("Unsupported audio format. Use WAV, OGG, MP3, MP4, M4A, FLAC or AAC.")
    media_type = mime.partition(";")[0].strip().lower()
    if media_type in PASSTHROUGH_MIMES:
        return audio, media_type
    if media_type != "audio/webm":
        raise ProviderError("Unsupported audio format. Use WAV, OGG, MP3, MP4, M4A, FLAC or AAC.")

    converter = shutil.which("ffmpeg")
    if not converter:
        raise ProviderError("WebM requires the free ffmpeg converter. Install ffmpeg on the server PATH or record WAV/OGG audio.")
    command = [
        converter, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-protocol_whitelist", "pipe", "-f", "webm", "-i", "pipe:0",
        "-map", "0:a:0", "-vn", "-sn", "-dn", "-t", "30",
        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        "-f", "s16le", "pipe:1",
    ]
    try:
        result = subprocess.run(command, input=audio, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=20, check=True, shell=False)
    except subprocess.TimeoutExpired:
        raise ProviderError("WebM conversion timed out after 20 seconds. Try a shorter recording.") from None
    except (OSError, subprocess.CalledProcessError):
        raise ProviderError("WebM audio could not be converted. Check the server's ffmpeg installation or record WAV/OGG audio.") from None
    pcm = result.stdout
    if not pcm or len(pcm) > MAX_PCM_BYTES or len(pcm) % 2:
        raise ProviderError("WebM conversion returned invalid or oversized audio. Try a shorter recording.")

    # ffmpeg writes unknown WAV lengths to a pipe; wrapping its bounded raw PCM
    # gives downstream clients an accurate seekable WAV header and sample count.
    output = io.BytesIO()
    with wave.open(output, "wb") as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(16000)
        recording.writeframes(pcm)
    return output.getvalue(), "audio/wav"
