"""Code-switching allowance (PLAN 5.3).

Known words and today's target words do not count against the budget. Every other
Chinese word counts. The budget is a share of all words in the reply, so a longer
reply may carry a few more new words.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from app.schemas import MAX_BAND


def target_ratio(
    level: int,
    switch_speed: float,
    *,
    level_coverage: float | None = None,
    speak_only_chinese: bool = False,
) -> float:
    """Share of all words that may be unknown Chinese words (0.05-1.0)."""
    if speak_only_chinese:
        return 1.0
    if level >= 1 and level_coverage is not None and level_coverage >= 0.9:
        return 1.0
    level = max(0, min(MAX_BAND, level))
    speed = max(0.0, min(1.0, switch_speed))
    ratio = 0.05 + 0.085 * level + 0.25 * speed
    return round(max(0.05, min(1.0, ratio)), 4)


@dataclass(frozen=True)
class CodeSwitchResult:
    ratio: float
    total_words: int
    unknown_count: int
    allowance: int
    passed: bool
    extra_indexes: tuple[int, ...] = ()


def validate(tokens: list[dict[str, Any]], ratio: float) -> CodeSwitchResult:
    total_words = sum(1 for t in tokens if t.get("lang") in ("zh", "en"))
    unknown = [
        i
        for i, t in enumerate(tokens)
        if t.get("lang") == "zh" and not t.get("known") and not t.get("is_target")
    ]
    allowance = math.ceil(ratio * total_words - 1e-9) if total_words else 0
    extra = tuple(unknown[allowance:])
    return CodeSwitchResult(
        ratio=ratio,
        total_words=total_words,
        unknown_count=len(unknown),
        allowance=allowance,
        passed=len(unknown) <= allowance,
        extra_indexes=extra,
    )


def regeneration_feedback(result: CodeSwitchResult) -> str:
    return (
        "That reply used "
        f"{result.unknown_count} Chinese words the student has not learned, but the "
        f"allowance for a reply of {result.total_words} words is {result.allowance}. "
        "Rewrite it. Use only known words and the target words in hanzi, plus English "
        "for anything else. Keep the same meaning and keep it short."
    )
