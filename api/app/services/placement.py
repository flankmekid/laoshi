"""Adaptive placement test rules and placement deck handling.

The placement test starts at HSK 1. Three correct answers in a row in one band
move the student up one band; two wrong answers in a band stop the test. The
test also stops after 25 items. The result is the highest band passed.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from psycopg import AsyncConnection

from app.schemas import MAX_BAND
from app.services.tests_gen import (
    make_listening_item,
    make_meaning_item,
    make_reading_item,
)

MAX_ITEMS = 25
PASS_STREAK = 3
STOP_WRONGS = 2
FIRST_BAND = 1
SEEN_STABILITY_DAYS = 7.0
SEEN_DIFFICULTY = 5.0
SEEN_LAST_RATING = 3


@dataclass(frozen=True)
class PlacementState:
    band: int = FIRST_BAND
    streak: int = 0
    wrongs: int = 0
    answered: int = 0
    highest_passed: int = 0
    asked: tuple[int, ...] = ()
    listening: bool = False

    @classmethod
    def from_dict(cls, value: dict[str, Any] | None) -> "PlacementState":
        value = value or {}
        return cls(
            band=max(FIRST_BAND, min(MAX_BAND, int(value.get("band") or FIRST_BAND))),
            streak=int(value.get("streak") or 0),
            wrongs=int(value.get("wrongs") or 0),
            answered=int(value.get("answered") or 0),
            highest_passed=max(0, min(MAX_BAND, int(value.get("highest_passed") or 0))),
            asked=tuple(int(item) for item in (value.get("asked") or [])),
            listening=bool(value.get("listening")),
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "band": self.band,
            "streak": self.streak,
            "wrongs": self.wrongs,
            "answered": self.answered,
            "highest_passed": self.highest_passed,
            "asked": list(self.asked),
            "listening": self.listening,
        }


def initial_state(*, listening: bool = False) -> PlacementState:
    return PlacementState(listening=listening)


def record_answer(state: PlacementState, *, word_id: int, correct: bool) -> tuple[PlacementState, bool]:
    """Apply one answer. Returns the new state and whether the test is over."""
    answered = state.answered + 1
    band = state.band
    streak = state.streak
    wrongs = state.wrongs
    highest_passed = state.highest_passed
    finished = False

    if correct:
        streak += 1
        if streak >= PASS_STREAK:
            highest_passed = max(highest_passed, band)
            if band >= MAX_BAND:
                finished = True
            else:
                band += 1
                streak = 0
                wrongs = 0
    else:
        wrongs += 1
        streak = 0
        if wrongs >= STOP_WRONGS:
            finished = True

    if answered >= MAX_ITEMS:
        finished = True

    return (
        PlacementState(
            band=band,
            streak=streak,
            wrongs=wrongs,
            answered=answered,
            highest_passed=highest_passed,
            asked=state.asked + (word_id,),
            listening=state.listening,
        ),
        finished,
    )


def new_word_start_band(placement_band: int | None) -> int:
    """The first band the student did not pass."""
    return max(FIRST_BAND, int(placement_band or 0) + 1)


def placement_seen_fields(now: datetime) -> dict[str, Any]:
    """FSRS card state for a word placed as 'seen' (first interval 7 days)."""
    return {
        "state": 2,
        "step": None,
        "stability": SEEN_STABILITY_DAYS,
        "difficulty": SEEN_DIFFICULTY,
        "due": now + timedelta(days=SEEN_STABILITY_DAYS),
        "last_review": now,
        "reps": 1,
        "lapses": 0,
        "last_rating": SEEN_LAST_RATING,
        "added_from": "placement",
    }


def placement_plan(
    rows: list[dict[str, Any]],
) -> tuple[list[int], list[dict[str, Any]], int]:
    """Split band words into inserts, safe updates, and protected cards.

    A card with any review log is never touched, so existing FSRS state (due,
    stability, difficulty, reps) survives a repeated placement. Cards that
    already have review progress are also left alone for the same reason.
    """
    inserts: list[int] = []
    updates: list[dict[str, Any]] = []
    skipped = 0
    for row in rows:
        word_id = int(row["word_id"])
        if row.get("user_word_id") is None:
            inserts.append(word_id)
            continue
        if row.get("has_review_log") or int(row.get("reps") or 0) > 0:
            skipped += 1
            continue
        updates.append(
            {
                "user_word_id": int(row["user_word_id"]),
                "word_id": word_id,
            }
        )
    return inserts, updates, skipped


def build_placement_item(
    index: int,
    pool: list[dict[str, Any]],
    asked: tuple[int, ...] | list[int],
    rng: random.Random,
    *,
    listening: bool,
) -> dict[str, Any] | None:
    """Build one adaptive item for the current band from the word pool."""
    if len(pool) < 4:
        return None
    asked_ids = set(int(item) for item in asked)
    available = [word for word in pool if int(word["id"]) not in asked_ids]
    if not available:
        return None
    kinds = ["meaning", "reading", "listening"] if listening else ["meaning", "reading"]
    builders = {
        "meaning": make_meaning_item,
        "reading": make_reading_item,
        "listening": make_listening_item,
    }
    order = list(available)
    rng.shuffle(order)
    for offset in range(len(order)):
        target = order[offset]
        kind = kinds[(index + offset) % len(kinds)]
        item = builders[kind](index, target, pool, rng)
        if item is not None:
            return item
    return None


async def apply_placement_words(
    conn: AsyncConnection,
    user_id: str,
    passed_band: int,
    now: datetime,
) -> dict[str, int]:
    """Add every word of the passed bands as seen, protecting real review data."""
    if passed_band <= 0:
        return {"inserted": 0, "updated": 0, "skipped": 0}
    passed_band = min(passed_band, MAX_BAND)
    cur = await conn.execute(
        "select w.id as word_id, uw.id as user_word_id, uw.reps, "
        "exists (select 1 from public.review_logs rl where rl.user_word_id = uw.id) "
        "as has_review_log "
        "from public.words w "
        "left join public.user_words uw on uw.user_id = %s and uw.word_id = w.id "
        "where w.hsk_band between 1 and %s",
        (user_id, passed_band),
    )
    rows = list(await cur.fetchall())
    inserts, updates, skipped = placement_plan(rows)
    fields = placement_seen_fields(now)
    async with conn.transaction():
        if inserts:
            async with conn.cursor() as cursor:
                await cursor.executemany(
                    "insert into public.user_words "
                    "(user_id, word_id, state, step, stability, difficulty, due, last_review, "
                    "reps, lapses, last_rating, added_from) "
                    "values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
                    "on conflict (user_id, word_id) do nothing",
                    [
                        (
                            user_id,
                            word_id,
                            fields["state"],
                            fields["step"],
                            fields["stability"],
                            fields["difficulty"],
                            fields["due"],
                            fields["last_review"],
                            fields["reps"],
                            fields["lapses"],
                            fields["last_rating"],
                            fields["added_from"],
                        )
                        for word_id in inserts
                    ],
                )
        if updates:
            await conn.execute(
                "update public.user_words uw set state = %s, step = %s, stability = %s, "
                "difficulty = %s, due = %s, last_review = %s, reps = %s, lapses = %s, "
                "last_rating = %s, added_from = %s "
                "where uw.id = any(%s) and uw.user_id = %s and uw.reps = 0 "
                "and not exists (select 1 from public.review_logs rl "
                "                where rl.user_word_id = uw.id)",
                (
                    fields["state"],
                    fields["step"],
                    fields["stability"],
                    fields["difficulty"],
                    fields["due"],
                    fields["last_review"],
                    fields["reps"],
                    fields["lapses"],
                    fields["last_rating"],
                    fields["added_from"],
                    [row["user_word_id"] for row in updates],
                    user_id,
                ),
            )
    return {"inserted": len(inserts), "updated": len(updates), "skipped": skipped}
