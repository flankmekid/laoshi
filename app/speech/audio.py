"""Audio helpers: ffmpeg conversion and WAV encoding (stdlib only)."""

import asyncio
import io
import shutil
import wave
from pathlib import Path

from app.speech.base import SpeechError

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # ~10 minutes of Opus; a push-to-talk clip is far smaller


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


async def to_wav_16k_mono(src: Path, dst: Path, timeout: float = 20.0) -> None:
    """Convert any browser recording (WebM/Opus, MP4/AAC, ...) to 16 kHz mono PCM WAV."""
    if not ffmpeg_available():
        raise SpeechError("ffmpeg is not installed")
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(dst),
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, err = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError:
        proc.kill()
        raise SpeechError("ffmpeg timed out") from None
    if proc.returncode != 0:
        raise SpeechError(f"could not decode the recording: {err.decode(errors='replace')[:200]}")


def wav_bytes(samples, sample_rate: int) -> bytes:
    """Encode float samples in [-1, 1] (numpy array or list) as 16-bit mono WAV."""
    import numpy as np

    pcm = (np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())
