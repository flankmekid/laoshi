"""FSRS-5 scheduling on the `fsrs` package (5.x series)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from datetime import timedelta
from functools import lru_cache
from typing import Any

from fsrs import Card, Rating, Scheduler, State

# The fsrs Scheduler defaults, kept here so the UI can show and edit them.
DEFAULT_LEARNING_STEPS = "1m 10m"

_STEP_PATTERN = re.compile(r"^(\d+)([smhd])$", re.IGNORECASE)
_STEP_UNITS = {
    "s": timedelta(seconds=1),
    "m": timedelta(minutes=1),
    "h": timedelta(hours=1),
    "d": timedelta(days=1),
}
_MAX_STEPS = 20
_MAX_STEP = timedelta(days=365)


def parse_steps(value: str | list[str] | tuple[str, ...] | None) -> tuple[timedelta, ...]:
    """Parse Anki-style steps such as "1m 10m" (or a list of tokens).

    An empty string means no steps: a new card graduates on its first rating.
    """
    if value is None:
        value = DEFAULT_LEARNING_STEPS
    if isinstance(value, (list, tuple)):
        value = " ".join(str(part) for part in value)
    tokens = [token for token in re.split(r"[\s,]+", str(value).strip()) if token]
    if len(tokens) > _MAX_STEPS:
        raise ValueError(f"use at most {_MAX_STEPS} learning steps")
    steps: list[timedelta] = []
    for token in tokens:
        match = _STEP_PATTERN.match(token)
        if match is None:
            raise ValueError(
                f"'{token}' is not a learning step; use a number and s, m, h or d, like 1m 10m"
            )
        amount = int(match.group(1))
        step = _STEP_UNITS[match.group(2).lower()] * amount
        if amount <= 0 or step > _MAX_STEP:
            raise ValueError(f"'{token}' is outside the supported range (up to 365d)")
        steps.append(step)
    return tuple(steps)


def format_steps(steps: tuple[timedelta, ...]) -> str:
    parts: list[str] = []
    for step in steps:
        seconds = int(step.total_seconds())
        if seconds and seconds % 86_400 == 0:
            parts.append(f"{seconds // 86_400}d")
        elif seconds and seconds % 3_600 == 0:
            parts.append(f"{seconds // 3_600}h")
        elif seconds and seconds % 60 == 0:
            parts.append(f"{seconds // 60}m")
        else:
            parts.append(f"{seconds}s")
    return " ".join(parts)


def normalize_learning_steps(value: str | list[str] | None) -> str:
    return format_steps(parse_steps(value))


@lru_cache(maxsize=32)
def _scheduler(learning_steps: tuple[timedelta, ...], fuzzing: bool) -> Scheduler:
    # Relearning steps keep the fsrs package default (one 10 minute step).
    return Scheduler(learning_steps=learning_steps, enable_fuzzing=fuzzing)


def scheduler_for(
    settings: dict[str, Any] | None = None, *, enable_fuzzing: bool = False
) -> Scheduler:
    steps = parse_steps((settings or {}).get("learning_steps"))
    return _scheduler(steps, enable_fuzzing)


@dataclass(frozen=True)
class ReviewOutcome:
    state: int
    step: int | None
    stability: float | None
    difficulty: float | None
    due: datetime
    last_review: datetime
    reps: int
    lapses: int
    last_rating: int
    elapsed_days: float
    scheduled_days: float


def new_card(now: datetime) -> dict[str, Any]:
    """Initial FSRS state for a word added to the deck."""
    card = Card(due=now)
    return {
        "state": int(card.state),
        "step": card.step,
        "stability": card.stability,
        "difficulty": card.difficulty,
        "due": card.due,
        "last_review": card.last_review,
        "reps": 0,
        "lapses": 0,
        "last_rating": None,
    }


def card_from_row(row: dict[str, Any]) -> Card:
    return Card(
        card_id=int(row.get("user_word_id") or row["id"]),
        state=State(int(row["state"])),
        step=row.get("step"),
        stability=row.get("stability"),
        difficulty=row.get("difficulty"),
        due=row["due"],
        last_review=row.get("last_review"),
    )


def apply_review(
    row: dict[str, Any],
    rating: int,
    now: datetime,
    *,
    duration_ms: int | None = None,
    settings: dict[str, Any] | None = None,
) -> ReviewOutcome:
    """Grade one card. `row` is a user_words row with FSRS fields."""
    if rating not in (1, 2, 3, 4):
        raise ValueError("rating must be 1-4")
    card = card_from_row(row)
    previous_state = card.state
    last_review = card.last_review
    new_card_state, _log = scheduler_for(settings).review_card(
        card, Rating(rating), now, review_duration=duration_ms
    )

    elapsed_days = 0.0
    if last_review is not None:
        elapsed_days = max(0.0, (now - last_review).total_seconds() / 86_400)
    scheduled_days = max(0.0, (new_card_state.due - now).total_seconds() / 86_400)

    lapses = int(row.get("lapses") or 0)
    if rating == 1 and previous_state == State.Review:
        lapses += 1

    return ReviewOutcome(
        state=int(new_card_state.state),
        step=new_card_state.step,
        stability=new_card_state.stability,
        difficulty=new_card_state.difficulty,
        due=new_card_state.due,
        last_review=new_card_state.last_review or now,
        reps=int(row.get("reps") or 0) + 1,
        lapses=lapses,
        last_rating=rating,
        elapsed_days=elapsed_days,
        scheduled_days=scheduled_days,
    )


def preview_intervals(
    row: dict[str, Any],
    now: datetime,
    settings: dict[str, Any] | None = None,
) -> dict[str, int]:
    """Next interval in seconds for each rating, computed by the FSRS scheduler.

    Fuzzing is off so the interval shown on a button is the interval that will
    be saved when that grade is pressed.
    """
    scheduler = scheduler_for(settings, enable_fuzzing=False)
    card = card_from_row(row)
    intervals: dict[str, int] = {}
    for rating in (1, 2, 3, 4):
        next_card, _log = scheduler.review_card(card, Rating(rating), now)
        seconds = max(0.0, (next_card.due - now).total_seconds())
        intervals[str(rating)] = int(round(seconds))
    return intervals
