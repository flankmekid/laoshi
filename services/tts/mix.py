"""Mixed English/Chinese text segmentation and WAV concatenation."""

from __future__ import annotations

import io
import re
import wave

_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def split_by_language(text: str) -> list[tuple[str, str]]:
    """Return (language, text) runs. CJK is `zh`; letters and digits are `en`.

    Spacing and punctuation stay attached to the run they follow, so a sentence-final
    Chinese full stop does not end up being read by the English voice.
    """
    segments: list[tuple[str, str]] = []
    buffer = ""
    language: str | None = None

    for char in text or "":
        if _CJK.match(char):
            kind = "zh"
        elif char.isalpha() or char.isdigit():
            kind = "en"
        else:
            kind = None

        if kind is None:
            buffer += char
            continue
        if language is None:
            language = kind
            buffer += char
            continue
        if kind == language:
            buffer += char
            continue
        if buffer.strip():
            segments.append((language, buffer))
        buffer = char
        language = kind

    if language is not None and buffer.strip():
        segments.append((language, buffer))
    return segments


def concat_wav(parts: list[bytes], gap_ms: int = 80) -> bytes:
    """Join 16-bit PCM WAV files that share channel count and sample rate."""
    if not parts:
        raise ValueError("no audio parts")
    if len(parts) == 1:
        return parts[0]

    first_params = None
    frames: list[bytes] = []
    for part in parts:
        with wave.open(io.BytesIO(part), "rb") as handle:
            params = handle.getparams()
            if first_params is None:
                first_params = params
            elif (
                params.nchannels != first_params.nchannels
                or params.sampwidth != first_params.sampwidth
                or params.framerate != first_params.framerate
            ):
                raise ValueError("cannot join WAV files with different formats")
            frames.append(handle.readframes(handle.getnframes()))

    assert first_params is not None
    silence_count = int(first_params.framerate * gap_ms / 1000)
    silence = b"\x00" * (silence_count * first_params.nchannels * first_params.sampwidth)
    joined = silence.join(frames)

    output = io.BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setnchannels(first_params.nchannels)
        writer.setsampwidth(first_params.sampwidth)
        writer.setframerate(first_params.framerate)
        writer.writeframes(joined)
    return output.getvalue()
