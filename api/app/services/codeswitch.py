"""Code-switching allowance.

Known words and today's target words are free. Every other Chinese word is new, and
new words are limited to a share of the Chinese in the reply. English words do not
count, so a long English explanation cannot buy extra unknown hanzi.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from app.schemas import MAX_BAND

# Even a short reply may introduce a phrase.
MIN_NEW_WORDS = 2


def vocabulary_reach(level: int, coverages: Iterable[float]) -> float:
    """Progress through the bands as one number, 0 to MAX_BAND.

    It is the sum of every band's coverage, so each learned word adds a little and
    finishing a band changes nothing by itself. A passed test sets a lower bound.
    """
    return min(float(MAX_BAND), max(float(level - 1), sum(coverages), 0.0))


def target_ratio(reach: float, switch_speed: float) -> float:
    """Share of the Chinese words in a reply that may be new (0.05-0.6)."""
    speed = max(0.0, min(1.0, switch_speed))
    return round(max(0.05, min(0.6, 0.08 + 0.05 * reach + 0.15 * speed)), 4)


def mandarin_share(reach: float, switch_speed: float) -> float:
    """Share of the reply to write in Mandarin (0.1-0.95)."""
    speed = max(0.0, min(1.0, switch_speed))
    return round(max(0.1, min(0.95, 0.2 + 0.11 * reach + 0.3 * (speed - 0.5))), 4)


@dataclass(frozen=True)
class CodeSwitchResult:
    ratio: float
    chinese_words: int
    unknown_count: int
    allowance: int
    passed: bool
    extra_indexes: tuple[int, ...] = ()


def validate(tokens: list[dict[str, Any]], ratio: float) -> CodeSwitchResult:
    chinese_words = sum(1 for t in tokens if t.get("lang") == "zh")
    unknown = [
        i
        for i, t in enumerate(tokens)
        if t.get("lang") == "zh" and not t.get("known") and not t.get("is_target")
    ]
    allowance = (
        max(MIN_NEW_WORDS, math.ceil(ratio * chinese_words - 1e-9)) if chinese_words else 0
    )
    extra = tuple(unknown[allowance:])
    return CodeSwitchResult(
        ratio=ratio,
        chinese_words=chinese_words,
        unknown_count=len(unknown),
        allowance=allowance,
        passed=len(unknown) <= allowance,
        extra_indexes=extra,
    )
