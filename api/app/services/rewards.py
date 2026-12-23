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

from app.services.content import lessons, step_results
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
    Quest("reuse", "Use yesterday’s word in a different exercise", "reuse", 1, 0, 5),
    Quest("retry", "Correct a past mistake", "retry", 1, 0, 5),
)
WEEKLY = (
    Quest("days", "Study on 4 days", "study_days", 4, 60, 40),
    Quest("skills", "Practise 3 different skills", "skills", 3, 40, 25),
    Quest("lesson", "Finish a lesson", "lessons", 1, 50, 35),
    Quest("subjects", "Reply on 3 different chat subjects", "subjects", 3, 0, 20),
)
ACHIEVEMENTS = (
    Quest("first-review", "First card", "reviews", 1, 10, 10),
    Quest("hundred-reviews", "A hundred cards", "reviews", 100, 50, 40),
    Quest("thousand-reviews", "A thousand cards", "reviews", 1000, 200, 150),
    Quest("first-ink", "First character from memory", "unaided_characters", 1, 10, 10),
    Quest("ink-30", "Thirty characters from memory", "distinct_characters", 30, 100, 80),
    Quest("first-lesson", "First lesson", "lessons", 1, 30, 30),
    Quest("three-lessons", "Finish three lessons", "lessons", 3, 100, 100),
    Quest("seven-days", "Seven days of study", "study_days", 7, 50, 50),
    Quest("thirty-days", "Thirty days of study", "study_days", 30, 200, 200),
    Quest("first-talk", "Send your first message", "messages", 1, 10, 10),
)


def catalog(moonlight_price: int) -> dict[str, dict[str, Any]]:
    return {
        "ink-indigo": {
            "title": "Indigo ink",
            "description": "Deep blue brush and pen strokes.",
            "price": 30,
        },
        "ink-plum": {
            "title": "Plum ink",
            "description": "A violet wash for your handwriting.",
            "price": 45,
        },
        "ink-amber": {
            "title": "Amber ink",
            "description": "Burnt honey that turns gold on night paper.",
            "price": 60,
        },
        "seal-spring": {
            "title": "Spring seal",
            "description": "A jade 春 stamp for your exported pieces.",
            "price": 75,
        },
        "paper-bamboo": {
            "title": "Bamboo paper",
            "description": "Pale green paper with pine guidelines.",
            "price": 150,
        },
        "paper-peach": {
            "title": "Peach paper",
            "description": "Warm pink paper with russet guidelines.",
            "price": 180,
        },
        "room-fireflies": {
            "title": "Firefly window",
            "description": "Golden lights drift outside the window in any room.",
            "price": 400,
        },
        "moonlight": {
            "title": "Moonlight",
            "description": "Yue's evening look: hair down, crescent clip, no glasses.",
            "price": moonlight_price,
        },
        "rain": {
            "title": "Rainy day",
            "description": "A yellow raincoat over a grey cable-knit jumper.",
            "price": 400,
        },
        "weekend": {
            "title": "Weekend",
            "description": "A navy sweatshirt with the sleeves pushed up, and jeans.",
            "price": 400,
        },
        "winter": {
            "title": "Winter coat",
            "description": "A camel coat and a red scarf.",
            "price": 500,
        },
        "festival": {
            "title": "Festival",
            "description": "A red jacket with knotted buttons and a black skirt.",
            "price": 600,
        },
        "hanfu": {
            "title": "Hanfu",
            "description": "Pale green Song-style robes over a dark blue skirt.",
            "price": 700,
        },
        "desk-persimmons": {
            "title": "Persimmons",
            "description": "Four ripe ones in a dark bowl.",
            "price": 100,
        },
        "desk-gaiwan": {
            "title": "Gaiwan",
            "description": "A celadon tea bowl with its lid and saucer.",
            "price": 120,
        },
        "desk-brushpot": {
            "title": "Brush pot",
            "description": "Five calligraphy brushes in a bamboo pot.",
            "price": 140,
        },
        "desk-steamer": {
            "title": "Soup dumplings",
            "description": "Four xiaolongbao in a bamboo steamer.",
            "price": 140,
        },
        "desk-bonsai": {
            "title": "Little pine",
            "description": "A pine bonsai in a blue pot.",
            "price": 160,
        },
        "desk-vase": {
            "title": "Plum blossom",
            "description": "A white branch in a porcelain vase.",
            "price": 160,
        },
        "desk-thermos": {
            "title": "Enamel thermos",
            "description": "Red with white peonies, as in the 1970s.",
            "price": 180,
        },
        "desk-goldfish": {
            "title": "Goldfish bowl",
            "description": "Two goldfish to keep her company.",
            "price": 200,
        },
        "desk-tiger": {
            "title": "Cloth tiger",
            "description": "A stitched tiger with 王 on its forehead.",
            "price": 220,
        },
        "desk-go": {
            "title": "Go board",
            "description": "A game in progress and a bowl of stones.",
            "price": 240,
        },
        "wall-knot": {
            "title": "Chinese knot",
            "description": "Red cord with a long tassel.",
            "price": 100,
        },
        "wall-fan": {
            "title": "Silk fan",
            "description": "A small bird on a blossoming branch.",
            "price": 140,
        },
        "wall-lanterns": {
            "title": "Paper lanterns",
            "description": "Two red lanterns on one cord.",
            "price": 160,
        },
        "wall-calligraphy": {
            "title": "Calligraphy scroll",
            "description": "The character 静, quiet, in black ink.",
            "price": 180,
        },
        "wall-kite": {
            "title": "Swallow kite",
            "description": "A Beijing kite in black, red and cream.",
            "price": 200,
        },
        "wall-landscape": {
            "title": "Landscape scroll",
            "description": "Misty mountains above a river.",
            "price": 240,
        },
        "frame-clouds": {
            "title": "Cloud frame",
            "description": "Curling clouds around your profile icon.",
            "price": 50,
        },
        "frame-bamboo": {
            "title": "Bamboo frame",
            "description": "A green stem bent into a ring.",
            "price": 50,
        },
        "frame-lattice": {
            "title": "Lattice frame",
            "description": "The pattern of an old wooden window.",
            "price": 60,
        },
        "frame-koi": {
            "title": "Koi frame",
            "description": "Two koi chasing each other.",
            "price": 80,
        },
        "frame-plum": {
            "title": "Plum blossom frame",
            "description": "Seven red blossoms on a dark branch.",
            "price": 80,
        },
        "frame-moon": {
            "title": "Moon phase frame",
            "description": "From new moon to full and back.",
            "price": 80,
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


def cosmetics_in(settings: dict[str, Any]) -> set[str]:
    """The shop items that these profile settings put on."""
    kinds = ("desk", "wall", "frame")
    items = {f"{kind}-{settings[kind]}" for kind in kinds if settings[kind] != "none"}
    if settings["outfit"] != "calligraphy":
        items.add(settings["outfit"])
    return items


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
    *,
    days: set[date] | None = None,
) -> dict[str, int]:
    start = start or datetime(2000, 1, 1, tzinfo=utcnow().tzinfo)
    end = end or utcnow() + timedelta(minutes=1)
    window = (user_id, start, end)
    # The learner's grade counts even when the shape check could not read the writing.
    cur = await conn.execute(
        "select count(*) filter (where skill = 'recognition' and rating is not null) as reviews, "
        "count(*) filter (where skill = 'handwriting' and assistance = 'none' "
        "  and (result in ('success', 'partial') or rating >= 2)) as unaided_characters, "
        "count(distinct character) filter (where skill = 'handwriting' "
        "  and assistance = 'none' and (result = 'success' or rating >= 3)) as distinct_characters, "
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
    if days is None:
        days = await study_days(conn, user_id, tz)
    counts["study_days"] = sum(1 for day in days if first <= day <= last)
    return counts


async def _practice_goals(
    conn: AsyncConnection, user_id: str, today: date, tz: str, now: datetime
) -> dict[str, int]:
    # A new skill or source is evidence of a different exercise. Replaying a
    # flashcard, looking up a word or viewing its answer is not.
    yesterday = datetime.combine(today - timedelta(days=1), datetime.min.time(), ZoneInfo(tz))
    cur = await conn.execute(
        """
        select
          count(*) filter (where e.word_id is not null and exists (
            select 1 from public.skill_events p
            where p.user_id = e.user_id and p.word_id = e.word_id
              and p.occurred_at >= %(yesterday)s and p.occurred_at < %(start)s
              and p.result in ('success', 'partial', 'fail')
              and (p.skill <> e.skill or p.source <> e.source)
          )) as reuse,
          count(*) filter (where (
            select p.result from public.skill_events p
            where p.user_id = e.user_id and p.skill = e.skill
              and p.occurred_at < e.occurred_at
              and p.result in ('success', 'fail')
              and (case when e.skill = 'handwriting' then p.character = e.character
                        else p.word_id = e.word_id end)
            order by p.occurred_at desc, p.id desc limit 1
          ) = 'fail') as retry
        from public.skill_events e
        where e.user_id = %(user)s and e.occurred_at between %(start)s and %(now)s
          and e.result = 'success' and e.assistance not in ('trace', 'lookup')
        """,
        {"user": user_id, "yesterday": yesterday, "start": study_day_start(now, tz), "now": now},
    )
    return await cur.fetchone()


async def _scene_rewards(conn: AsyncConnection, user_id: str, receipt: list[dict[str, Any]]) -> int:
    """The scripted exchange only emits a result once the goal is reached.

    False means they needed a retry. Skipping leaves no result at that step.
    """
    cur = await conn.execute(
        "select lesson_id, results from public.lesson_progress p where p.user_id = %s "
        "and status <> 'skipped' and results <> '{}'::jsonb "
        "and not exists (select 1 from public.reward_ledger l where l.user_id = p.user_id "
        "and l.ref_key = 'scene:' || p.lesson_id)",
        (user_id,),
    )
    for row in await cur.fetchall():
        lesson = lessons().get(row["lesson_id"])
        if not lesson:
            continue
        results = step_results(lesson, row["results"])
        if any(step["kind"] == "roleplay" and step["id"] in results for step in lesson["steps"]):
            if await award(conn, user_id, f"scene:{lesson['id']}", lesson["title"], coins=10):
                receipt.append({"title": lesson["title"], "coins": 10, "xp": 0})
    cur = await conn.execute(
        "select count(*) as n from public.reward_ledger where user_id = %s and ref_key like 'scene:%%'",
        (user_id,),
    )
    return (await cur.fetchone())["n"]


async def _settle(
    conn: AsyncConnection,
    user_id: str,
    quests: tuple[Quest, ...],
    counts: dict[str, int],
    prefix: str,
    *,
    receipt: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Pay recurring quests automatically. Achievements wait for an explicit claim."""
    cur = await conn.execute(
        "select ref_key from public.reward_ledger where user_id = %s and ref_key = any(%s)",
        (user_id, [f"{prefix}:{quest.id}" for quest in quests]),
    )
    paid = {row["ref_key"] for row in await cur.fetchall()}
    out = []
    for quest in quests:
        key = f"{prefix}:{quest.id}"
        claimed = key in paid
        done = claimed or counts[quest.counter] >= quest.goal
        if receipt is not None and done and not claimed:
            if await award(conn, user_id, key, quest.title, xp=quest.xp, coins=quest.coins):
                receipt.append({"title": quest.title, "coins": quest.coins, "xp": quest.xp})
            claimed = True
        out.append(
            {
                "id": quest.id,
                "title": quest.title,
                "progress": quest.goal if done else counts[quest.counter],
                "goal": quest.goal,
                "done": done,
                "claimed": claimed,
                "xp": quest.xp,
                "coins": quest.coins,
            }
        )
    return out


async def claim_achievements(
    conn: AsyncConnection, user_id: str, tz: str, target: str
) -> dict[str, Any]:
    selected = [q for q in ACHIEVEMENTS if target in ("all", q.id)]
    if not selected:
        raise KeyError(target)
    claimed = []
    async with conn.transaction():
        await conn.execute(
            "select 1 from public.profiles where user_id = %s for update", (user_id,)
        )
        counts = await counters(conn, user_id, tz)
        for quest in selected:
            if counts[quest.counter] >= quest.goal and await award(
                conn, user_id, f"achievement:{quest.id}", quest.title,
                xp=quest.xp, coins=quest.coins,
            ):
                claimed.append(quest.id)
        return {"claimed": claimed, **await totals(conn, user_id)}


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
    week_start = datetime.combine(monday, datetime.min.time(), ZoneInfo(tz))
    days = await study_days(conn, user_id, tz)
    day_counts = await counters(conn, user_id, tz, day_start, days=days)
    day_counts.update(await _practice_goals(conn, user_id, today, tz, now))
    week_counts = await counters(conn, user_id, tz, week_start, days=days)
    cur = await conn.execute(
        "select count(distinct nullif(lower(trim(coalesce(s.meta ->> 'starter_subject', s.topic))), '')) "
        "as subjects from public.sessions s join public.messages m on m.session_id = s.id "
        "where s.user_id = %s and m.user_id = s.user_id and s.kind = 'chat' "
        "and m.role = 'user' and m.created_at >= %s and trim(m.text) <> ''",
        (user_id, week_start),
    )
    week_counts["subjects"] = (await cur.fetchone())["subjects"]
    receipt: list[dict[str, Any]] = []
    daily = await _settle(
        conn, user_id, DAILY, day_counts, f"quest:d:{today}", receipt=receipt
    )
    weekly = await _settle(
        conn, user_id, WEEKLY, week_counts, f"quest:w:{monday}", receipt=receipt
    )
    lifetime = await counters(conn, user_id, tz, days=days)
    achievements = await _settle(
        conn, user_id, ACHIEVEMENTS, lifetime, "achievement"
    )
    scenes = await _scene_rewards(conn, user_id, receipt)
    total = await totals(conn, user_id)
    level = level_for(total["xp"])
    current, best = streak(days, today)
    cur = await conn.execute(
        "select skill, count(*) filter (where assistance = 'none' and result = 'success') as unaided, "
        "count(*) as attempts from public.skill_events "
        "where user_id = %s and result <> 'exposure' group by skill",
        (user_id,),
    )
    return {
        **total,
        "receipt": receipt,
        "studied_today": today in days,
        "week": [
            {"date": day, "studied": day in days, "today": day == today}
            for day in (monday + timedelta(days=n) for n in range(7))
        ],
        "level": level,
        "level_start": xp_for_level(level),
        "next_level": xp_for_level(level + 1),
        "streak": {"current": current, "best": best, "total_days": lifetime["study_days"]},
        "daily": daily,
        "weekly": weekly,
        "achievements": achievements,
        "scenes": scenes,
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
    cur = await conn.execute(
        "select count(distinct word_id) as words_practised, count(distinct word_id) "
        "  filter (where result = 'success' and assistance = 'none') as words_recalled "
        "from public.skill_events where user_id = %s and occurred_at >= %s and occurred_at < %s "
        "and result in ('success', 'partial', 'fail') and assistance not in ('trace', 'lookup')",
        (user_id, start, end),
    )
    counts.update(await cur.fetchone())
    # The sentence to revisit belongs to the word that took the most attempts and was recalled.
    cur = await conn.execute(
        "select w.id, w.hanzi, w.pinyin, w.example_zh, w.example_en "
        "from public.skill_events e join public.words w on w.id = e.word_id "
        "where e.user_id = %s and e.occurred_at >= %s and e.occurred_at < %s "
        "and e.result in ('success', 'partial', 'fail') and coalesce(w.example_zh, '') <> '' "
        "group by w.id having bool_or(e.result = 'success' and e.assistance = 'none') "
        "order by count(*) filter (where e.result <> 'success') desc, count(*) desc, w.id limit 1",
        (user_id, start, end),
    )
    return {"month": f"{year:04d}-{month:02d}", **counts, "example": await cur.fetchone()}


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
