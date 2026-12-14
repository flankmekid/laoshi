"""HSK level estimate from band coverage and test results (PLAN 5.6)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.schemas import BAND_LABELS, MAX_BAND

COVERAGE_THRESHOLD = 0.8
ONLY_CHINESE_THRESHOLD = 0.9


@dataclass(frozen=True)
class BandStat:
    band: int
    total: int
    known: int
    learning: int = 0

    @property
    def coverage(self) -> float:
        return self.known / self.total if self.total else 0.0


@dataclass(frozen=True)
class TestSignal:
    band: int
    passed: bool
    created_at: datetime | None = None
    id: int | None = None


@dataclass(frozen=True)
class Estimate:
    level: int
    label: str
    progress: float
    bands: list[BandStat] = field(default_factory=list)
    only_chinese: bool = False


def base_level(bands: list[BandStat]) -> int:
    level = 0
    for stat in sorted(bands, key=lambda b: b.band):
        if stat.total and stat.coverage >= COVERAGE_THRESHOLD:
            level = max(level, stat.band)
    return min(level, MAX_BAND)


def latest_signals(tests: list[TestSignal]) -> list[TestSignal]:
    """Newest result per band. A retest replaces the older result."""
    newest: dict[int, TestSignal] = {}
    for signal in tests:
        key = (signal.created_at.timestamp() if signal.created_at else 0.0, signal.id or 0)
        current = newest.get(signal.band)
        if current is None:
            newest[signal.band] = signal
            continue
        current_key = (
            current.created_at.timestamp() if current.created_at else 0.0,
            current.id or 0,
        )
        if key >= current_key:
            newest[signal.band] = signal
    return [newest[b] for b in sorted(newest)]


def adjusted_level(base: int, tests: list[TestSignal]) -> int:
    """Passed tests raise the floor; failed tests cap the level at band - 1.

    The cap wins when two signals conflict, so a failed lower-band test is never
    overridden by a passed higher-band test.
    """
    level = base
    floor = 0
    cap = MAX_BAND
    for signal in latest_signals(tests):
        band = max(1, min(signal.band, MAX_BAND))
        if signal.passed:
            floor = max(floor, band)
        else:
            cap = min(cap, band - 1)
    return max(0, min(MAX_BAND, max(level, floor), cap))


def compute_estimate(
    totals: dict[int, int],
    known: dict[int, int],
    tests: list[TestSignal] | None = None,
    learning: dict[int, int] | None = None,
) -> Estimate:
    learning = learning or {}
    bands = [
        BandStat(
            band=band,
            total=int(totals.get(band, 0)),
            known=int(known.get(band, 0)),
            learning=int(learning.get(band, 0)),
        )
        for band in range(1, MAX_BAND + 1)
    ]
    base = base_level(bands)
    level = adjusted_level(base, tests or [])

    if level >= MAX_BAND:
        progress_band = MAX_BAND
    else:
        progress_band = level + 1
    progress = next((b.coverage for b in bands if b.band == progress_band), 0.0)

    current_band = max(1, level)
    current_coverage = next((b.coverage for b in bands if b.band == current_band), 0.0)
    only_chinese = level >= 1 and current_coverage >= ONLY_CHINESE_THRESHOLD

    label = "HSK 0" if level == 0 else f"HSK {BAND_LABELS.get(level, level)}"
    return Estimate(
        level=level,
        label=label,
        progress=max(0.0, min(1.0, progress)),
        bands=bands,
        only_chinese=only_chinese,
    )
