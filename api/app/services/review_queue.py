"""FSRS review queue: due cards plus daily new-word allowance (PLAN 6.3 / 1a)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from psycopg import AsyncConnection

from app.schemas import MAX_BAND
from app.services.progress import compute_user_estimate
from app.services.serializers import word_public
from app.timeutil import study_day_start

log = logging.getLogger("laoshi.review")

_QUEUE_COLUMNS = (
    "uw.id as user_word_id, uw.state, uw.step, uw.stability, uw.difficulty, uw.due, "
    "uw.last_review, uw.reps, uw.lapses, uw.known, uw.last_rating, uw.added_from, "
    "w.id, w.hanzi, w.traditional, w.pinyin, w.pinyin_numbered, w.meanings, w.hsk_band, "
    "w.frequency_rank, w.source, w.pos, w.example_zh, w.example_pinyin, w.example_en"
)


@dataclass
class Queue:
    due: list[dict[str, Any]] = field(default_factory=list)
    new: list[dict[str, Any]] = field(default_factory=list)
    due_total: int = 0
    new_on_deck: int = 0
    remaining_new: int = 0
    new_per_day: int = 0


def queue_item(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "user_word_id": row["user_word_id"],
        "word": word_public(row),
        "state": row["state"],
        "step": row["step"],
        "stability": row["stability"],
        "difficulty": row["difficulty"],
        "due": row["due"],
        "reps": row["reps"],
        "lapses": row["lapses"],
        "known": bool(row["known"]),
        "last_rating": row["last_rating"],
        "added_from": row["added_from"],
    }


async def first_reviews_today(
    conn: AsyncConnection, user_id: str, day_start: datetime
) -> int:
    cur = await conn.execute(
        "select count(*) as n from ("
        "  select user_word_id, min(reviewed_at) as first from public.review_logs "
        "  where user_id = %s group by user_word_id"
        ") f where f.first >= %s",
        (user_id, day_start),
    )
    return int((await cur.fetchone())["n"])


async def build_queue(
    conn: AsyncConnection,
    user_id: str,
    settings: dict[str, Any],
    now: datetime,
    tz: str,
    *,
    fetch_limit: int = 60,
) -> Queue:
    new_per_day = int(settings.get("new_words_per_day", 10))
    day_start = study_day_start(now, tz)
    used_new = await first_reviews_today(conn, user_id, day_start)
    remaining_new = max(0, new_per_day - used_new)

    cur = await conn.execute(
        "select count(*) as n from public.user_words where user_id = %s and reps = 0",
        (user_id,),
    )
    new_on_deck = int((await cur.fetchone())["n"])

    to_introduce = max(0, remaining_new - new_on_deck)
    if to_introduce > 0:
        estimate = await compute_user_estimate(conn, user_id)
        # Start at the current band; when it runs out the next bands follow.
        target_band = max(1, min(MAX_BAND, estimate.level))
        async with conn.transaction():
            await conn.execute(
                "insert into public.user_words (user_id, word_id, added_from) "
                "select %s, w.id, 'review' from public.words w "
                "where w.hsk_band is not null and w.hsk_band >= %s "
                "and not exists (select 1 from public.user_words uw "
                "                where uw.user_id = %s and uw.word_id = w.id) "
                "order by w.hsk_band, w.frequency_rank nulls last, w.id "
                "limit %s "
                "on conflict (user_id, word_id) do nothing",
                (user_id, target_band, user_id, to_introduce),
            )
        cur = await conn.execute(
            "select count(*) as n from public.user_words where user_id = %s and reps = 0",
            (user_id,),
        )
        new_on_deck = int((await cur.fetchone())["n"])

    cur = await conn.execute(
        "select count(*) as n from public.user_words where user_id = %s and reps > 0 and due <= %s",
        (user_id, now),
    )
    due_total = int((await cur.fetchone())["n"])

    cur = await conn.execute(
        f"select {_QUEUE_COLUMNS} from public.user_words uw "
        "join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.reps > 0 and uw.due <= %s "
        "order by uw.due asc, uw.id asc limit %s",
        (user_id, now, fetch_limit),
    )
    due = [queue_item(row) for row in await cur.fetchall()]

    cur = await conn.execute(
        f"select {_QUEUE_COLUMNS} from public.user_words uw "
        "join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.reps = 0 "
        "order by w.hsk_band nulls last, w.frequency_rank nulls last, w.id "
        "limit %s",
        (user_id, remaining_new),
    )
    new = [queue_item(row) for row in await cur.fetchall()]

    return Queue(
        due=due,
        new=new,
        due_total=due_total,
        new_on_deck=new_on_deck,
        remaining_new=remaining_new,
        new_per_day=new_per_day,
    )
