"""XP, levels, quests, achievements, streaks and earned coins.

Nothing here can be lost: the ledger is append-only, quests simply restart, and an
absence never lowers a level, a balance or an unlock.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from psycopg import AsyncConnection

from app.timeutil import study_day, study_day_start, utcnow


class PurchaseError(RuntimeError):
    pass


@dataclass(frozen=True)
class Quest:
    id: str
    title: str
    counter: str
    goal: int
    xp: int
    coins: int


DAILY = (
    Quest("cards", "Review 10 cards", "reviews", 10, 15, 10),
    Quest("ink", "Write 3 characters from memory", "unaided_characters", 3, 15, 10),
    Quest("talk", "Say 3 things to your teacher", "messages", 3, 10, 5),
)
WEEKLY = (
    Quest("days", "Study on 4 days", "study_days", 4, 60, 40),
    Quest("skills", "Practise 3 different skills", "skills", 3, 40, 25),
    Quest("lesson", "Finish a lesson", "lessons", 1, 50, 35),
)
ACHIEVEMENTS = (
    Quest("first-review", "First card", "reviews", 1, 10, 10),
    Quest("hundred-reviews", "A hundred cards", "reviews", 100, 50, 40),
    Quest("thousand-reviews", "A thousand cards", "reviews", 1000, 200, 150),
    Quest("first-ink", "First character from memory", "unaided_characters", 1, 10, 10),
    Quest("ink-30", "Thirty characters from memory", "distinct_characters", 30, 100, 80),
    Quest("first-lesson", "First lesson", "lessons", 1, 30, 30),
    Quest("three-lessons", "Ready to travel", "lessons", 3, 100, 100),
    Quest("seven-days", "Seven days of study", "study_days", 7, 50, 50),
    Quest("thirty-days", "Thirty days of study", "study_days", 30, 200, 200),
    Quest("first-talk", "First conversation", "messages", 1, 10, 10),
)


def catalog(moonlight_price: int) -> dict[str, dict[str, Any]]:
    return {
        "moonlight": {
            "title": "Moonlight",
            "description": "Yue's evening look: hair down, crescent clip, no glasses.",
            "price": moonlight_price,
        },
        "paper-moon": {
            "title": "Moonlit paper",
            "description": "A cool blue-grey sheet for Ink.",
            "price": 120,
        },
        "seal-yue": {
            "title": "Study seal",
            "description": "A red 月 seal on the pieces you export.",
            "price": 80,
        },
    }


def xp_for_level(level: int) -> int:
    """Total XP at which a level starts: 0, 60, 180, 360, ..."""
    return 30 * level * (level - 1)


def level_for(xp: int) -> int:
    level = 1
    while xp >= xp_for_level(level + 1):
        level += 1
    return level


def streak(days: set[date], today: date) -> tuple[int, int]:
    """Current and best run of study days. Today still counts as open."""
    best = run = 0
    previous: date | None = None
    for day in sorted(days):
        run = run + 1 if previous == day - timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    current = run if previous is not None and (today - previous).days <= 1 else 0
    return current, best


async def award(
    conn: AsyncConnection, user_id: str, ref_key: str, reason: str, *, xp: int = 0, coins: int = 0
) -> bool:
    cur = await conn.execute(
        "insert into public.reward_ledger (user_id, ref_key, reason, xp, coins) "
        "values (%s, %s, %s, %s, %s) on conflict (user_id, ref_key) do nothing returning 1",
        (user_id, ref_key, reason, xp, coins),
    )
    return await cur.fetchone() is not None


async def study_days(conn: AsyncConnection, user_id: str, tz: str) -> set[date]:
    cur = await conn.execute(
        "select distinct (at at time zone %s)::date as day from ("
        "  select occurred_at as at from public.skill_events "
        "  where user_id = %s and result <> 'exposure' "
        "  union all "
        "  select created_at from public.messages where user_id = %s and role = 'user'"
        ") activity",
        (tz, user_id, user_id),
    )
    return {row["day"] for row in await cur.fetchall()}


async def counters(
    conn: AsyncConnection,
    user_id: str,
    tz: str,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict[str, int]:
    start = start or datetime(2000, 1, 1, tzinfo=utcnow().tzinfo)
    end = end or utcnow() + timedelta(minutes=1)
    window = (user_id, start, end)
    cur = await conn.execute(
        "select count(*) filter (where skill = 'recognition' and rating is not null) as reviews, "
        "count(*) filter (where skill = 'handwriting' and assistance = 'none' "
        "  and result in ('success', 'partial')) as unaided_characters, "
        "count(distinct character) filter (where skill = 'handwriting' "
        "  and assistance = 'none' and result = 'success') as distinct_characters, "
        "count(distinct skill) filter (where result <> 'exposure') as skills, "
        "coalesce(sum(least(duration_ms, 120000)), 0) / 60000 as minutes "
        "from public.skill_events "
        "where user_id = %s and occurred_at >= %s and occurred_at < %s",
        window,
    )
    counts = {key: int(value) for key, value in (await cur.fetchone()).items()}
    cur = await conn.execute(
        "select count(*) as n from public.messages "
        "where user_id = %s and created_at >= %s and created_at < %s and role = 'user'",
        window,
    )
    counts["messages"] = int((await cur.fetchone())["n"])
    cur = await conn.execute(
        "select count(*) as n from public.lesson_progress "
        "where user_id = %s and completed_at >= %s and completed_at < %s",
        window,
    )
    counts["lessons"] = int((await cur.fetchone())["n"])
    first, last = study_day(start, tz), study_day(end, tz)
    days = await study_days(conn, user_id, tz)
    counts["study_days"] = sum(1 for day in days if first <= day <= last)
    return counts


async def _settle(
    conn: AsyncConnection,
    user_id: str,
    quests: tuple[Quest, ...],
    counts: dict[str, int],
    prefix: str,
) -> list[dict[str, Any]]:
    """Award every finished quest once and describe the whole set."""
    out = []
    for quest in quests:
        done = counts[quest.counter] >= quest.goal
        if done:
            await award(
                conn, user_id, f"{prefix}:{quest.id}", quest.title, xp=quest.xp, coins=quest.coins
            )
        out.append(
            {
                "id": quest.id,
                "title": quest.title,
                "progress": min(counts[quest.counter], quest.goal),
                "goal": quest.goal,
                "done": done,
                "xp": quest.xp,
                "coins": quest.coins,
            }
        )
    return out


async def totals(conn: AsyncConnection, user_id: str) -> dict[str, int]:
    cur = await conn.execute(
        "select coalesce(sum(xp), 0) as xp, coalesce(sum(coins), 0) as coins "
        "from public.reward_ledger where user_id = %s",
        (user_id,),
    )
    row = await cur.fetchone()
    return {"xp": int(row["xp"]), "coins": int(row["coins"])}


async def unlocked(conn: AsyncConnection, user_id: str) -> list[str]:
    cur = await conn.execute(
        "select item_id from public.unlocks where user_id = %s order by created_at", (user_id,)
    )
    return [row["item_id"] for row in await cur.fetchall()]


async def progress(conn: AsyncConnection, user_id: str, tz: str) -> dict[str, Any]:
    now = utcnow()
    today = study_day(now, tz)
    day_start = study_day_start(now, tz)
    monday = today - timedelta(days=today.weekday())
    week_start = study_day_start(now - timedelta(days=today.weekday()), tz)
    daily = await _settle(
        conn, user_id, DAILY, await counters(conn, user_id, tz, day_start), f"quest:d:{today}"
    )
    weekly = await _settle(
        conn, user_id, WEEKLY, await counters(conn, user_id, tz, week_start), f"quest:w:{monday}"
    )
    lifetime = await counters(conn, user_id, tz)
    achievements = await _settle(conn, user_id, ACHIEVEMENTS, lifetime, "achievement")
    total = await totals(conn, user_id)
    level = level_for(total["xp"])
    current, best = streak(await study_days(conn, user_id, tz), today)
    cur = await conn.execute(
        "select skill, count(*) filter (where assistance = 'none' and result = 'success') as unaided, "
        "count(*) as attempts from public.skill_events "
        "where user_id = %s and result <> 'exposure' group by skill",
        (user_id,),
    )
    return {
        **total,
        "level": level,
        "level_start": xp_for_level(level),
        "next_level": xp_for_level(level + 1),
        "streak": {"current": current, "best": best, "total_days": lifetime["study_days"]},
        "daily": daily,
        "weekly": weekly,
        "achievements": achievements,
        "skills": {
            row["skill"]: {"unaided": row["unaided"], "attempts": row["attempts"]}
            for row in await cur.fetchall()
        },
        "unlocked": await unlocked(conn, user_id),
    }


async def monthly_report(
    conn: AsyncConnection, user_id: str, tz: str, year: int, month: int
) -> dict[str, Any]:
    zone = ZoneInfo(tz)
    start = datetime(year, month, 1, tzinfo=zone)
    end = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=zone)
    counts = await counters(conn, user_id, tz, start, end - timedelta(microseconds=1))
    cur = await conn.execute(
        "select count(*) as n from (select user_word_id, min(reviewed_at) as first "
        "from public.review_logs where user_id = %s group by user_word_id) f "
        "where first >= %s and first < %s",
        (user_id, start, end),
    )
    counts["new_words"] = int((await cur.fetchone())["n"])
    cur = await conn.execute(
        "select coalesce(sum(xp), 0) as xp from public.reward_ledger "
        "where user_id = %s and created_at >= %s and created_at < %s",
        (user_id, start, end),
    )
    counts["xp"] = int((await cur.fetchone())["xp"])
    return {"month": f"{year:04d}-{month:02d}", **counts}


async def purchase(
    conn: AsyncConnection, user_id: str, item_id: str, moonlight_price: int
) -> dict[str, Any]:
    item = catalog(moonlight_price).get(item_id)
    if item is None:
        raise PurchaseError("that item does not exist")
    async with conn.transaction():
        # The profile row serializes purchases, so two taps cannot spend the same coins.
        await conn.execute(
            "select 1 from public.profiles where user_id = %s for update", (user_id,)
        )
        if item_id in await unlocked(conn, user_id):
            return {"item_id": item_id, "coins": (await totals(conn, user_id))["coins"]}
        coins = (await totals(conn, user_id))["coins"]
        if coins < item["price"]:
            raise PurchaseError(f"{item['title']} needs {item['price'] - coins} more coins")
        await award(
            conn, user_id, f"buy:{item_id}", f"Unlocked {item['title']}", coins=-item["price"]
        )
        await conn.execute(
            "insert into public.unlocks (user_id, item_id) values (%s, %s)", (user_id, item_id)
        )
    return {"item_id": item_id, "coins": coins - item["price"]}
