"""Evidence and schedules per skill.

Recognition lives in ``user_words``. Every other skill gets a ``skill_cards`` row on
its first explicit, unaided attempt. Chat success, lookups, hints and tracing are
stored as evidence only and never become an FSRS rating.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from psycopg import AsyncConnection

from app.services.rewards import award
from app.services.srs import apply_review
from app.timeutil import utcnow

SCHEDULED_SKILLS = (
    "meaning", "listening", "pronunciation", "production", "context", "handwriting",
)
EVENT_XP = {"success": 3, "partial": 2, "fail": 2, "uncertain": 1, "exposure": 0}

Status = Literal["applied", "duplicate", "conflict", "missing"]



@dataclass(frozen=True)
class Evidence:
    skill: str
    source: str
    result: str
    event_id: UUID | None = None
    word_id: int | None = None
    character: str | None = None
    assistance: str = "none"
    rating: int | None = None
    duration_ms: int | None = None
    session_id: str | None = None
    occurred_at: datetime | None = None
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ReviewWrite:
    status: Status
    card: dict[str, Any] | None = None
    elapsed_days: float = 0.0
    scheduled_days: float = 0.0


def result_for_rating(rating: int) -> str:
    return {1: "fail", 2: "partial"}.get(rating, "success")


def attempt_time(occurred_at: datetime | None, last_review: datetime | None) -> datetime:
    """When the attempt happened, never in the future and never before the last review."""
    now = utcnow()
    moment = min(occurred_at or now, now)
    return max(moment, last_review) if last_review is not None else moment


async def record_evidence(conn: AsyncConnection, user_id: str, evidence: Evidence) -> bool:
    """Store one event. Returns False when this event id was already stored."""
    event_id = evidence.event_id or uuid4()
    cur = await conn.execute(
        "insert into public.skill_events (user_id, event_id, skill, word_id, character, source, "
        "assistance, result, rating, duration_ms, session_id, detail, occurred_at) "
        "values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s) "
        "on conflict (user_id, event_id) do nothing returning id",
        (
            user_id,
            event_id,
            evidence.skill,
            evidence.word_id,
            evidence.character,
            evidence.source,
            evidence.assistance,
            evidence.result,
            evidence.rating,
            evidence.duration_ms,
            evidence.session_id,
            json.dumps(evidence.detail, ensure_ascii=False),
            min(evidence.occurred_at or utcnow(), utcnow()),
        ),
    )
    if await cur.fetchone() is None:
        return False
    xp = EVENT_XP[evidence.result]
    if xp:
        await award(conn, user_id, f"event:{event_id}", f"{evidence.skill} practice", xp=xp)
    return True


async def _write_card(
    conn: AsyncConnection, table: str, row: dict[str, Any], outcome: Any
) -> dict[str, Any]:
    cur = await conn.execute(
        f"update public.{table} set state = %s, step = %s, stability = %s, difficulty = %s, "
        "due = %s, last_review = %s, reps = %s, lapses = %s, last_rating = %s, "
        f"version = version + 1 where id = %s returning *",
        (
            outcome.state,
            outcome.step,
            outcome.stability,
            outcome.difficulty,
            outcome.due,
            outcome.last_review,
            outcome.reps,
            outcome.lapses,
            outcome.last_rating,
            row["id"],
        ),
    )
    return await cur.fetchone()


def superseded(row: dict[str, Any], version: int | None, moment: datetime) -> bool:
    """True when another device already answered the showing this attempt belongs to.

    A changed version alone is not a conflict: if the card had come due again by the
    time of the attempt, both answers are real reviews.
    """
    return version is not None and row["version"] != version and row["due"] > moment


async def save_review(
    conn: AsyncConnection,
    user_id: str,
    *,
    user_word_id: int,
    rating: int,
    settings: dict[str, Any],
    version: int | None = None,
    event_id: UUID | None = None,
    occurred_at: datetime | None = None,
    duration_ms: int | None = None,
    session_id: str | None = None,
) -> ReviewWrite:
    """Grade a recognition card exactly once, under a row lock."""
    event_id = event_id or uuid4()
    async with conn.transaction():
        cur = await conn.execute(
            "select * from public.user_words where id = %s and user_id = %s for update",
            (user_word_id, user_id),
        )
        row = await cur.fetchone()
        if row is None:
            return ReviewWrite("missing")
        cur = await conn.execute(
            "select 1 from public.review_logs where user_id = %s and event_id = %s",
            (user_id, event_id),
        )
        if await cur.fetchone() is not None:
            return ReviewWrite("duplicate", row)
        moment = attempt_time(occurred_at, None)
        if superseded(row, version, moment):
            return ReviewWrite("conflict", row)
        moment = attempt_time(occurred_at, row["last_review"])
        outcome = apply_review(row, rating, moment, duration_ms=duration_ms, settings=settings)
        card = await _write_card(conn, "user_words", row, outcome)
        await conn.execute(
            "insert into public.review_logs (user_id, user_word_id, rating, reviewed_at, "
            "elapsed_days, scheduled_days, duration_ms, event_id) "
            "values (%s, %s, %s, %s, %s, %s, %s, %s)",
            (
                user_id,
                user_word_id,
                rating,
                moment,
                outcome.elapsed_days,
                outcome.scheduled_days,
                duration_ms,
                event_id,
            ),
        )
        await record_evidence(
            conn,
            user_id,
            Evidence(
                skill="recognition",
                source="review",
                result=result_for_rating(rating),
                rating=rating,
                event_id=event_id,
                word_id=row["word_id"],
                duration_ms=duration_ms,
                session_id=session_id,
                occurred_at=moment,
            ),
        )
    return ReviewWrite("applied", card, outcome.elapsed_days, outcome.scheduled_days)


async def save_attempt(
    conn: AsyncConnection,
    user_id: str,
    evidence: Evidence,
    *,
    settings: dict[str, Any],
    version: int | None = None,
) -> ReviewWrite:
    """Store a skill attempt, and schedule it when it was an explicit unaided recall."""
    graded = (
        evidence.rating is not None
        and evidence.assistance == "none"
        and evidence.skill in SCHEDULED_SKILLS
    )
    async with conn.transaction():
        if not graded:
            stored = await record_evidence(conn, user_id, evidence)
            return ReviewWrite("applied" if stored else "duplicate")

        item_key = evidence.character if evidence.skill == "handwriting" else str(evidence.word_id)
        moment = attempt_time(evidence.occurred_at, None)
        await conn.execute(
            "insert into public.skill_cards (user_id, skill, item_key, word_id, character, due) "
            "values (%s, %s, %s, %s, %s, %s) on conflict (user_id, skill, item_key) do nothing",
            (user_id, evidence.skill, item_key, evidence.word_id, evidence.character, moment),
        )
        cur = await conn.execute(
            "select * from public.skill_cards "
            "where user_id = %s and skill = %s and item_key = %s for update",
            (user_id, evidence.skill, item_key),
        )
        row = await cur.fetchone()
        cur = await conn.execute(
            "select 1 from public.skill_events where user_id = %s and event_id = %s",
            (user_id, evidence.event_id),
        )
        if await cur.fetchone() is not None:
            return ReviewWrite("duplicate", row)
        if row["reps"] and superseded(row, version, moment):
            return ReviewWrite("conflict", row)
        outcome = apply_review(
            row,
            evidence.rating,
            attempt_time(evidence.occurred_at, row["last_review"]),
            settings=settings,
        )
        card = await _write_card(conn, "skill_cards", row, outcome)
        await record_evidence(conn, user_id, evidence)
    return ReviewWrite("applied", card, outcome.elapsed_days, outcome.scheduled_days)


async def weak_skills(
    conn: AsyncConnection, user_id: str, word_ids: list[int], focus: list[str]
) -> dict[int, str]:
    """The skill to practise next for each word: least unaided success, learner focus first."""
    if not word_ids:
        return {}
    cur = await conn.execute(
        "select word_id, skill, "
        "count(*) filter (where result = 'success' and assistance = 'none') as wins, "
        "count(*) filter (where source = 'lookup' or assistance <> 'none' or result = 'fail') "
        "  as needs "
        "from public.skill_events where user_id = %s and word_id = any(%s) "
        "and occurred_at > now() - interval '60 days' group by word_id, skill",
        (user_id, word_ids),
    )
    stats = {(r["word_id"], r["skill"]): (r["wins"], r["needs"]) for r in await cur.fetchall()}
    candidates = ("production", "listening", "context", "meaning")

    def score(word_id: int, skill: str) -> tuple:
        wins, needs = stats.get((word_id, skill), (0, 0))
        return (wins - needs - (2 if skill in focus else 0), candidates.index(skill))

    return {w: min(candidates, key=lambda skill: score(w, skill)) for w in word_ids}
