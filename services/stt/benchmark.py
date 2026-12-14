"""Benchmark faster-whisper on the homelab CPU (PLAN 8.1).

Run inside the STT container:

    docker compose exec stt python benchmark.py /models/sample.wav --models small medium

The target is under 2 seconds of transcription time for a 5 second clip.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
from pathlib import Path

DEFAULT_DIR = os.getenv("STT_MODEL_DIR", "/models/whisper")


def run(model_name: str, audio: Path, runs: int, compute_type: str) -> dict:
    from faster_whisper import WhisperModel

    started = time.perf_counter()
    model = WhisperModel(
        model_name,
        device="cpu",
        compute_type=compute_type,
        download_root=DEFAULT_DIR,
    )
    load = time.perf_counter() - started
    timings = []
    text = ""
    for _ in range(runs):
        started = time.perf_counter()
        segments, _info = model.transcribe(
            str(audio),
            language="zh",
            beam_size=5,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        text = "".join(segment.text for segment in segments).strip()
        timings.append(time.perf_counter() - started)
    return {
        "model": model_name,
        "compute_type": compute_type,
        "load_seconds": round(load, 2),
        "runs": runs,
        "median_seconds": round(statistics.median(timings), 2),
        "min_seconds": round(min(timings), 2),
        "max_seconds": round(max(timings), 2),
        "text": text,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path, help="a 5 second Mandarin WAV/WebM/MP4 clip")
    parser.add_argument("--models", nargs="+", default=["small", "medium"])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--compute", default=os.getenv("STT_COMPUTE_TYPE", "int8"))
    args = parser.parse_args()
    results = [run(name, args.audio, args.runs, args.compute) for name in args.models]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
