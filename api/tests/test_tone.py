from __future__ import annotations

import io
import wave

import numpy as np

from app.services.tone import (
    _features,
    _predict_tone,
    analyze_tone,
    syllables_from_words,
)


def test_syllables_follow_word_timings_and_tones() -> None:
    syllables = syllables_from_words(
        [
            {"word": "你好", "start": 1.0, "end": 1.4},
            {"word": "世界", "start": 1.4, "end": 1.8},
        ]
    )
    assert [item["char"] for item in syllables] == ["你", "好", "世", "界"]
    assert [item["expected_tone"] for item in syllables] == [3, 3, 4, 4]
    assert syllables[0]["pinyin"] == "nǐ"
    assert syllables[0]["start"] == 1.0
    assert syllables[0]["end"] == 1.2
    assert syllables[1]["end"] == 1.4
    assert syllables[2]["start"] == 1.4
    assert syllables[3]["end"] == 1.8


def test_syllables_skip_latin_and_punctuation() -> None:
    syllables = syllables_from_words(
        [{"word": "Hello, 你好!", "start": 0.0, "end": 0.8}]
    )
    assert [item["char"] for item in syllables] == ["你", "好"]
    assert syllables[0]["start"] == 0.0
    assert syllables[1]["end"] == 0.8


def test_tone_shape_classifier() -> None:
    duration = 0.4
    cases = {
        1: [4.0, 4.0, 4.0, 4.0, 4.0],
        2: [0.0, 1.0, 2.0, 3.0, 4.0],
        3: [1.0, 0.0, -2.0, -3.0, -1.0, 1.0],
        4: [5.0, 4.0, 3.0, 2.0, 0.0],
        5: [0.0, 0.0, 0.0, 0.0],
    }
    for expected, values in cases.items():
        array = np.asarray(values)
        times = np.linspace(0.0, 1.0, len(array))
        features = _features(array, times)
        assert features is not None
        predicted, confidence = _predict_tone(features, 0.1 if expected == 5 else duration)
        assert predicted == expected
        assert 0.0 < confidence <= 1.0


def _synthetic_audio() -> bytes:
    sample_rate = 16_000

    def syllable(f0_start: float, f0_mid: float, f0_end: float) -> np.ndarray:
        count = int(sample_rate * 0.5)
        t = np.linspace(0.0, 1.0, count)
        f0 = np.where(
            t < 0.55,
            f0_start + (f0_mid - f0_start) * (t / 0.55),
            f0_mid + (f0_end - f0_mid) * ((t - 0.55) / 0.45),
        )
        phase = 2 * np.pi * np.cumsum(f0) / sample_rate
        envelope = np.minimum(1.0, np.minimum(t * 20, (1.0 - t) * 20))
        return (
            np.sin(phase)
            + 0.5 * np.sin(2 * phase)
            + 0.25 * np.sin(3 * phase)
        ) * 0.25 * envelope

    signal = np.concatenate([syllable(150, 110, 160), syllable(150, 110, 160)])
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.writeframes((signal * 32767).astype("<i2").tobytes())
    return buffer.getvalue()


def test_analyze_tone_returns_a_pitch_report() -> None:
    report = analyze_tone(
        _synthetic_audio(), [{"word": "你好", "start": 0.0, "end": 1.0}]
    )
    assert report is not None
    assert report["experimental"] is True
    assert [item["char"] for item in report["syllables"]] == ["你", "好"]
    for item in report["syllables"]:
        assert item["status"] != "unclear"
        assert item["points"]
        assert item["predicted_tone"] in {1, 2, 3, 4, 5}
    assert 0.0 <= report["accuracy"] <= 1.0
