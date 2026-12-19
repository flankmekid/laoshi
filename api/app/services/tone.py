"""Experimental local tone scoring for spoken Mandarin.

The Phase 4 spike in PLAN.md calls for comparing MFA + parselmouth with a cloud
pronunciation API. This module is the first local cut: word timings from the STT service
(Whisper) provide coarse syllable boundaries, parselmouth extracts F0, and simple contour
rules classify each syllable. It is deliberately labelled experimental; the pitch estimate
needs real recordings before it can be treated as a reliable grade.

It does not use MFA yet. The alignment seam is `syllables_from_words`, so a later MFA
aligner can replace the Whisper word timings without changing the API or UI contract.
"""

from __future__ import annotations

import logging
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
import parselmouth
import pypinyin
from pypinyin import Style

log = logging.getLogger("laoshi.tone")

_TONE_NUM = re.compile(r"(\d)$")
_HANZI = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

# Pairs of tones that are acoustically close enough to show as "close" rather than wrong.
_CLOSE = {(2, 3), (3, 2), (3, 4), (4, 3), (3, 5), (5, 3)}
_PITCH_FLOOR = 60.0
_PITCH_CEILING = 500.0
_PITCH_SCALE = {"min": -12.0, "max": 12.0}


class ToneError(RuntimeError):
    pass


def _tone_number(numbered: str) -> int:
    match = _TONE_NUM.search(numbered)
    return int(match.group(1)) if match else 5


def _word_pinyin(word: str) -> tuple[list[str], list[str], list[int]] | None:
    """Return marked pinyin, numbered pinyin and tone numbers for the hanzi in a word."""
    chars = _HANZI.findall(word)
    if not chars:
        return None
    hanzi = "".join(chars)
    marked = pypinyin.lazy_pinyin(
        hanzi, style=Style.TONE, neutral_tone_with_five=True, errors="ignore"
    )
    numbered = pypinyin.lazy_pinyin(
        hanzi, style=Style.TONE3, neutral_tone_with_five=True, errors="ignore"
    )
    if len(marked) != len(chars) or len(numbered) != len(chars):
        # Fall back to one character at a time for unusual entries.
        marked = [
            pypinyin.pinyin(char, style=Style.TONE, neutral_tone_with_five=True)[0][0]
            for char in chars
        ]
        numbered = [
            pypinyin.pinyin(char, style=Style.TONE3, neutral_tone_with_five=True)[0][0]
            for char in chars
        ]
    return marked, numbered, [_tone_number(value) for value in numbered]


def syllables_from_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Turn STT word timings into one equal-time slice per hanzi."""
    syllables: list[dict[str, Any]] = []
    for word in words or []:
        text = str(word.get("word") or "")
        try:
            start = float(word.get("start"))
            end = float(word.get("end"))
        except (TypeError, ValueError):
            continue
        if not text or end <= start:
            continue
        pinyin = _word_pinyin(text)
        if pinyin is None:
            continue
        marked, numbered, tones = pinyin
        chars = _HANZI.findall(text)
        span = end - start
        for index, char in enumerate(chars):
            syllables.append(
                {
                    "char": char,
                    "pinyin": marked[index],
                    "pinyin_numbered": numbered[index],
                    "expected_tone": tones[index],
                    "start": start + span * index / len(chars),
                    "end": start + span * (index + 1) / len(chars),
                }
            )
    syllables.sort(key=lambda item: item["start"])
    return syllables


def _convert_to_wav(audio: bytes) -> tuple[tempfile.TemporaryDirectory, Path]:
    import imageio_ffmpeg

    folder = tempfile.TemporaryDirectory(prefix="laoshi-tone-")
    source = Path(folder.name) / "input.audio"
    target = Path(folder.name) / "input.wav"
    source.write_bytes(audio)
    try:
        subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(source),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-f",
                "wav",
                str(target),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except FileNotFoundError as e:
        folder.cleanup()
        raise ToneError("ffmpeg is not available for tone analysis") from e
    except subprocess.TimeoutExpired as e:
        folder.cleanup()
        raise ToneError("ffmpeg timed out while preparing the recording") from e
    except subprocess.CalledProcessError as e:
        folder.cleanup()
        detail = (e.stderr or "").strip().splitlines()[-1:] or ["unknown ffmpeg error"]
        raise ToneError(f"could not decode the recording: {detail[0]}") from e
    return folder, target


def recording_seconds(audio: bytes) -> float:
    directory, path = _convert_to_wav(audio)
    with directory, wave.open(str(path)) as recording:
        return recording.getnframes() / recording.getframerate()


def _features(values: np.ndarray, times: np.ndarray) -> dict[str, float] | None:
    if len(values) < 4:
        return None
    head = max(1, int(len(values) * 0.2))
    start = float(np.mean(values[:head]))
    end = float(np.mean(values[-head:]))
    mean = float(np.mean(values))
    low = float(np.min(values))
    high = float(np.max(values))
    low_index = int(np.argmin(values))
    return {
        "start": start,
        "end": end,
        "mean": mean,
        "min": low,
        "max": high,
        "delta": end - start,
        "range": high - low,
        "min_pos": float(times[low_index]) if len(times) == len(values) else 0.5,
    }


def _predict_tone(features: dict[str, float], duration: float) -> tuple[int | None, float]:
    """Classify a syllable contour using coarse speech-tone shapes.

    Values are semitones relative to the speaker's median F0. The rules are intentionally
    conservative: when the contour is too short or too flat to separate, a neutral tone is
    reported and the confidence stays low. ``None`` means there was not enough voiced audio.
    """
    delta = features["delta"]
    spread = features["range"]
    mean = features["mean"]
    low = features["min"]
    start = features["start"]
    end = features["end"]
    low_pos = features["min_pos"]

    # A short, low-energy, flat syllable is most likely neutral.
    if duration <= 0.14 and spread <= 3.0 and abs(delta) <= 2.0 and mean <= 1.5:
        return 5, 0.55

    # A dip in the middle with both ends above the low point is the tone 3 signature.
    dip = (
        0.18 < low_pos < 0.82
        and low <= start - 1.0
        and low <= end - 1.5
    )
    if dip:
        return 3, 0.72

    if delta <= -2.5:
        return 4, min(0.9, 0.6 + abs(delta) * 0.05)
    if delta >= 2.5:
        return 2, min(0.9, 0.6 + delta * 0.05)

    if spread <= 3.0 and abs(delta) <= 2.0:
        if mean >= 1.2:
            return 1, 0.65
        if mean <= -1.2:
            return 3, 0.6
        return 5, 0.45

    if delta <= -1.5:
        return 4, 0.55
    if delta >= 1.5:
        return 2, 0.55

    if mean >= 1.0:
        return 1, 0.5
    if mean <= -1.0:
        return 3, 0.5
    return 5, 0.4


def _status(predicted: int | None, expected: int) -> tuple[str, float]:
    if predicted is None:
        return "unclear", 0.0
    if predicted == expected:
        return "correct", 1.0
    if (predicted, expected) in _CLOSE:
        return "close", 0.5
    return "wrong", 0.0


def _contour_points(values: np.ndarray, times: np.ndarray) -> list[dict[str, float]]:
    if len(values) == 0:
        return []
    if len(values) <= 20:
        return [
            {"t": round(float(t), 3), "st": round(float(v), 2)}
            for t, v in zip(times, values)
        ]
    sampled = np.linspace(0.0, 1.0, 20)
    interpolated = np.interp(sampled, times, values)
    return [
        {"t": round(float(t), 3), "st": round(float(v), 2)}
        for t, v in zip(sampled, interpolated)
    ]


def analyze_tone(audio: bytes, words: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return a per-syllable report, or None when there is no Chinese to analyse."""
    syllables = syllables_from_words(words)
    if not syllables:
        return None

    folder, wav_path = _convert_to_wav(audio)
    try:
        sound = parselmouth.Sound(str(wav_path))
        pitch = sound.to_pitch(
            time_step=0.01, pitch_floor=_PITCH_FLOOR, pitch_ceiling=_PITCH_CEILING
        )
        frequency = np.asarray(pitch.selected_array["frequency"], dtype=float)
        times = np.asarray(pitch.xs(), dtype=float)
    except Exception as e:  # noqa: BLE001
        raise ToneError(f"could not analyse the recording's pitch: {e}") from e
    finally:
        folder.cleanup()

    voiced = frequency > 0
    if not np.any(voiced):
        return None
    median = float(np.median(frequency[voiced]))
    semitones = np.full_like(frequency, np.nan)
    semitones[voiced] = 12.0 * np.log2(frequency[voiced] / median)

    output: list[dict[str, Any]] = []
    for syllable in syllables:
        start, end = float(syllable["start"]), float(syllable["end"])
        duration = max(0.0, end - start)
        mask = (times >= start) & (times <= end) & voiced
        values = semitones[mask]
        seconds = times[mask]
        features = _features(values, np.clip((seconds - start) / duration if duration else 0, 0, 1))
        voiced_ratio = min(1.0, float(len(values)) * 0.01 / duration) if duration else 0.0
        predicted: int | None = None
        confidence = 0.0
        if features is not None and duration >= 0.08 and voiced_ratio >= 0.15:
            predicted, confidence = _predict_tone(features, duration)
            confidence *= min(1.0, 0.5 + voiced_ratio)
        status, score = _status(predicted, syllable["expected_tone"])
        normalized = (
            np.clip((seconds - start) / duration, 0, 1)
            if duration and len(seconds)
            else np.asarray([], dtype=float)
        )
        output.append(
            {
                **syllable,
                "predicted_tone": predicted,
                "status": status,
                "score": score,
                "confidence": round(float(confidence), 2),
                "points": _contour_points(values, normalized),
            }
        )

    if not output:
        return None
    accuracy = sum(item["score"] for item in output) / len(output)
    return {
        "experimental": True,
        "provider": "local-whisper-parselmouth",
        "accuracy": round(accuracy, 3),
        "pitch_scale": _PITCH_SCALE,
        "syllables": output,
    }
