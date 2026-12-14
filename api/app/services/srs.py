"""FSRS-5 scheduling on the `fsrs` package (5.x series)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from fsrs import Card, Rating, Scheduler, State

_scheduler = Scheduler()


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
        card_id=int(row["id"]),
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
) -> ReviewOutcome:
    """Grade one card. `row` is a user_words row with FSRS fields."""
    if rating not in (1, 2, 3, 4):
        raise ValueError("rating must be 1-4")
    card = card_from_row(row)
    previous_state = card.state
    last_review = card.last_review
    new_card_state, _log = _scheduler.review_card(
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
