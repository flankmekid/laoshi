"""One review queue: due cards first, due skill checks spaced between them, then new words.

Curriculum words and approved chat words have separate daily limits.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from psycopg import AsyncConnection

from app.services.placement import new_word_start_band
from app.services.serializers import word_public
from app.services.srs import preview_intervals
from app.timeutil import study_day_start

log = logging.getLogger("laoshi.review")

_QUEUE_COLUMNS = (
    "uw.id as user_word_id, uw.state, uw.step, uw.stability, uw.difficulty, uw.due, "
    "uw.last_review, uw.reps, uw.lapses, uw.known, uw.last_rating, uw.added_from, uw.version, "
    "w.id, w.hanzi, w.traditional, w.pinyin, w.pinyin_numbered, w.meanings, w.hsk_band, "
    "w.frequency_rank, w.source, w.pos, w.example_zh, w.example_pinyin, w.example_en"
)


NEW_CARD_SECONDS = 25
SKILL_CARD_SECONDS = 20
DEFAULT_CARD_SECONDS = 9
# Cards between two exercises on the same word, so one does not give away the other.
SKILL_GAP = 5
RETURN_AFTER_DAYS = 14


@dataclass
class Queue:
    due: list[dict[str, Any]] = field(default_factory=list)
    skills: list[dict[str, Any]] = field(default_factory=list)
    new: list[dict[str, Any]] = field(default_factory=list)
    due_total: int = 0
    new_on_deck: int = 0
    remaining_new: int = 0
    new_per_day: int = 0
    learning_later_count: int = 0
    learning_later_next_due: datetime | None = None
    postponed: int = 0
    days_away: int = 0


def queue_item(
    row: dict[str, Any],
    now: datetime | None = None,
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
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
        "version": row["version"],
        "added_from": row["added_from"],
        "intervals": preview_intervals(row, now, settings) if now is not None else {},
    }


async def first_reviews_today(
    conn: AsyncConnection, user_id: str, day_start: datetime
) -> dict[str, int]:
    """New words started today, split into curriculum and chat words."""
    cur = await conn.execute(
        "select count(*) filter (where uw.added_from = 'chat') as chat, "
        "count(*) filter (where uw.added_from <> 'chat') as curriculum from ("
        "  select user_word_id, min(reviewed_at) as first from public.review_logs "
        "  where user_id = %s group by user_word_id"
        ") f join public.user_words uw on uw.id = f.user_word_id where f.first >= %s",
        (user_id, day_start),
    )
    return dict(await cur.fetchone())


async def due_skill_cards(
    conn: AsyncConnection, user_id: str, now: datetime, settings: dict[str, Any], limit: int = 20
) -> list[dict[str, Any]]:
    """Skill checks that are due, skipping words answered in the last ten minutes."""
    cur = await conn.execute(
        "select sc.id as skill_card_id, sc.skill, sc.character, sc.state, sc.step, sc.stability, "
        "sc.difficulty, sc.due, sc.last_review, sc.reps, sc.lapses, sc.last_rating, sc.version, w.* "
        "from public.skill_cards sc "
        "left join lateral (select * from public.words where id = coalesce(sc.word_id, ("
        "  select w2.id from public.words w2 where w2.hanzi = sc.character "
        "  order by (w2.hsk_band is null), w2.hsk_band, w2.id limit 1))) w on true "
        "where sc.user_id = %s and sc.reps > 0 and sc.due <= %s "
        "and not exists (select 1 from public.skill_events e where e.user_id = sc.user_id "
        "  and e.word_id = sc.word_id and e.occurred_at > %s - interval '10 minutes') "
        "order by sc.due, sc.id limit %s",
        (user_id, now, now, limit),
    )
    return [
        {
            "skill_card_id": row["skill_card_id"],
            "skill": row["skill"],
            "character": row["character"],
            "word": word_public(row) if row["id"] is not None else None,
            "due": row["due"],
            "reps": row["reps"],
            "version": row["version"],
            "intervals": preview_intervals({**row, "id": row["skill_card_id"]}, now, settings),
        }
        for row in await cur.fetchall()
    ]


def fit_budget(
    due: list[dict[str, Any]],
    skills: list[dict[str, Any]],
    new: list[dict[str, Any]],
    minutes: int | None,
    card_seconds: float,
) -> tuple[list, list, list, int]:
    """Keep what fits the chosen time: due cards, then skill checks, then new words.

    Cards that do not fit stay due. The count of those is returned, never hidden.
    """
    if not minutes:
        return due, skills, new, 0
    seconds = minutes * 60
    kept: list[list[dict[str, Any]]] = []
    for items, cost in (
        (due, card_seconds),
        (skills, SKILL_CARD_SECONDS),
        (new, NEW_CARD_SECONDS),
    ):
        count = min(len(items), int(seconds // cost))
        seconds -= count * cost
        kept.append(items[:count])
    # A very short session still offers one card.
    if not any(kept) and (due or skills or new):
        kept[0 if due else 1 if skills else 2] = (due or skills or new)[:1]
    postponed = len(due) + len(skills) - len(kept[0]) - len(kept[1])
    return kept[0], kept[1], kept[2], postponed


def interleave(
    cards: list[dict[str, Any]], skills: list[dict[str, Any]], gap: int = SKILL_GAP
) -> list[dict[str, Any]]:
    """Spread skill checks through the cards, at least ``gap`` away from the same word.

    A check that cannot be placed safely is left out and stays due.
    """
    queue = list(cards)

    def related(a: dict[str, Any], b: dict[str, Any]) -> bool:
        first, second = a.get("word") or {}, b.get("word") or {}
        if first.get("id") is not None and first.get("id") == second.get("id"):
            return True
        for one, other in ((a, second), (b, first)):
            character = one.get("character")
            if character and character in (other.get("hanzi") or ""):
                return True
        return False

    for number, skill in enumerate(skills, start=1):
        wanted = number * 3 + number - 1
        spots = sorted(range(len(queue) + 1), key=lambda i: (abs(i - wanted), i))
        for spot in spots:
            nearby = queue[max(0, spot - gap) : spot + gap]
            if not any(related(skill, other) for other in nearby):
                queue.insert(spot, skill)
                break
    return queue


async def diagnostic_cards(
    conn: AsyncConnection, user_id: str, settings: dict[str, Any], now: datetime, limit: int = 8
) -> list[dict[str, Any]]:
    """A short check after a break: studied words sampled evenly from weak to strong."""
    cur = await conn.execute(
        f"select * from (select {_QUEUE_COLUMNS}, "
        "ntile(%s) over (order by uw.stability nulls first, uw.id) as slice, "
        "row_number() over (order by uw.stability nulls first, uw.id) as position "
        "from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.reps > 0) ranked order by slice, position",
        (limit, user_id),
    )
    picked: dict[int, dict[str, Any]] = {}
    for row in await cur.fetchall():
        picked.setdefault(row["slice"], row)
    return [queue_item(row, now, settings) for row in picked.values()]


async def build_queue(
    conn: AsyncConnection,
    user_id: str,
    settings: dict[str, Any],
    now: datetime,
    tz: str,
    *,
    fetch_limit: int = 60,
    minutes: int | None = None,
) -> Queue:
    new_per_day = int(settings.get("new_words_per_day", 10))
    day_start = study_day_start(now, tz)
    started = await first_reviews_today(conn, user_id, day_start)
    remaining_new = max(0, new_per_day - started["curriculum"])
    remaining_chat = max(0, int(settings.get("chat_words_per_day", 3)) - started["chat"])

    cur = await conn.execute(
        "select count(*) as n from public.user_words "
        "where user_id = %s and reps = 0 and added_from <> 'chat'",
        (user_id,),
    )
    new_on_deck = int((await cur.fetchone())["n"])

    to_introduce = max(0, remaining_new - new_on_deck)
    if to_introduce > 0:
        # New cards always run band first, then most frequent first inside a band:
        # HSK 1 from the top, then HSK 2, and so on. Placement skips bands the
        # student already passed.
        start_band = new_word_start_band(settings.get("placement_band"))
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
                (user_id, start_band, user_id, to_introduce),
            )
        cur = await conn.execute(
            "select count(*) as n from public.user_words "
            "where user_id = %s and reps = 0 and added_from <> 'chat'",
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
    due = [queue_item(row, now, settings) for row in await cur.fetchall()]

    new: list[dict[str, Any]] = []
    for chat_words, limit in ((True, remaining_chat), (False, remaining_new)):
        cur = await conn.execute(
            f"select {_QUEUE_COLUMNS} from public.user_words uw "
            "join public.words w on w.id = uw.word_id "
            "where uw.user_id = %s and uw.reps = 0 and (uw.added_from = 'chat') = %s "
            "order by w.hsk_band nulls last, w.frequency_rank nulls last, w.id "
            "limit %s",
            (user_id, chat_words, limit),
        )
        new.extend(queue_item(row, now, settings) for row in await cur.fetchall())

    skills = await due_skill_cards(conn, user_id, now, settings)
    cur = await conn.execute(
        "select percentile_cont(0.5) within group (order by duration_ms) as pace, "
        "max(reviewed_at) as latest from (select duration_ms, reviewed_at "
        "from public.review_logs where user_id = %s order by reviewed_at desc limit 200) recent",
        (user_id,),
    )
    recent = await cur.fetchone()
    pace = float(recent["pace"]) / 1000 if recent["pace"] else DEFAULT_CARD_SECONDS
    days_away = (now - recent["latest"]).days if recent["latest"] else 0
    due, skills, new, postponed = fit_budget(
        due, skills, new, minutes, min(60.0, max(3.0, pace))
    )
    if minutes:
        postponed += max(0, due_total - fetch_limit)

    # Learning/relearning cards whose short next step is still ahead. They stay
    # out of `due` and get their own counter so the queue only counts due cards.
    cur = await conn.execute(
        "select count(*) as n, min(due) as next_due from public.user_words "
        "where user_id = %s and reps > 0 and state in (1, 3) and due > %s",
        (user_id, now),
    )
    later = await cur.fetchone()
    learning_later_count = int(later["n"] or 0)
    learning_later_next_due = later["next_due"]

    return Queue(
        due=due,
        skills=skills,
        new=new,
        due_total=due_total,
        new_on_deck=new_on_deck,
        remaining_new=remaining_new,
        new_per_day=new_per_day,
        learning_later_count=learning_later_count,
        learning_later_next_due=learning_later_next_due,
        postponed=postponed,
        days_away=days_away,
    )
