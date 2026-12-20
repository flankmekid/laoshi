"""Vocabulary milestones, finished bands and letters. Each is reached once and kept."""

from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection

from app.schemas import BAND_LABELS
from app.services.content import full_item, letters
from app.services.estimate import COVERAGE_THRESHOLD
from app.services.rewards import award, totals
from app.services.study import EVIDENCE

# Coins for each number of known words.
MILESTONES = {10: 20, 50: 40, 100: 60, 250: 100, 500: 150, 1000: 300}
EARLY_GOAL = 10
EARLY = f"recalled-{EARLY_GOAL}"
# The known flag follows the learner's own setting. A lower setting cannot earn coins.
KNOWN_DAYS = 21
KNOWN = (
    "select uw.word_id, uw.last_review as at from public.user_words uw "
    f"where uw.user_id = %(user)s and uw.known and uw.stability >= {KNOWN_DAYS}"
)


def describe(keepsake_id: str) -> dict[str, Any]:
    kind, _, value = keepsake_id.partition("-")
    number = int(value)
    titles = {
        "recalled": f"{number} words remembered on another day",
        "known": f"{number:,} words known",
        "level": f"HSK {BAND_LABELS.get(number, number)} vocabulary",
        "letter": f"A letter for HSK {BAND_LABELS.get(number, number)}",
    }
    return {
        "id": keepsake_id,
        "kind": kind,
        "number": number,
        "title": titles[kind],
        "coins": MILESTONES.get(number, 0) if kind == "known" else 0,
    }


async def _keep(
    conn: AsyncConnection, user_id: str, tz: str, keepsake_id: str, source: str,
    *, band: int | None = None, limit: int = 3,
) -> None:
    """Store the keepsake with the latest words behind it."""
    await conn.execute(
        "insert into public.keepsakes (user_id, id, words) select %(user)s, %(id)s, "
        "coalesce(jsonb_agg(jsonb_build_object('id', t.id, 'hanzi', t.hanzi, 'pinyin', t.pinyin, "
        "  'meaning', coalesce(t.meanings ->> 0, '')) order by t.at desc, t.id), '[]'::jsonb) "
        f"from (select w.id, w.hanzi, w.pinyin, w.meanings, s.at from ({source}) s "
        "  join public.words w on w.id = s.word_id "
        "  where %(band)s::int is null or w.hsk_band <= %(band)s "
        "  order by s.at desc, w.id limit %(limit)s) t "
        "on conflict (user_id, id) do nothing",
        {"user": user_id, "tz": tz, "id": keepsake_id, "band": band, "limit": limit},
    )


async def settle(conn: AsyncConnection, user_id: str, tz: str) -> None:
    """Record everything reached so far. A later lapse takes nothing back."""
    cur = await conn.execute("select id from public.keepsakes where user_id = %s", (user_id,))
    held = {row["id"] for row in await cur.fetchall()}
    params = {"user": user_id, "tz": tz}

    if EARLY not in held:
        again = f"select word_id, last_recall as at from ({EVIDENCE}) v where v.days > 1"
        cur = await conn.execute(f"select count(*) as n from ({again}) r", params)
        if (await cur.fetchone())["n"] >= EARLY_GOAL:
            await _keep(conn, user_id, tz, EARLY, again)

    cur = await conn.execute(
        "select w.hsk_band as band, count(*) as total, count(k.word_id) as known "
        f"from public.words w left join ({KNOWN}) k on k.word_id = w.id "
        "where w.hsk_band is not null or k.word_id is not null group by w.hsk_band",
        params,
    )
    rows = await cur.fetchall()
    known = sum(row["known"] for row in rows)
    for goal in MILESTONES:
        if known >= goal and f"known-{goal}" not in held:
            await _keep(conn, user_id, tz, f"known-{goal}", KNOWN)
    for row in rows:
        band = row["band"]
        if band and f"level-{band}" not in held and row["known"] >= COVERAGE_THRESHOLD * row["total"]:
            await _keep(conn, user_id, tz, f"level-{band}", KNOWN, band=band)

    cur = await conn.execute(
        "select distinct t.hsk_band as band from public.test_results r "
        "join public.tests t on t.id = r.test_id where r.user_id = %s and r.passed",
        (user_id,),
    )
    recalled = f"select word_id, last_recall as at from ({EVIDENCE}) v where v.days > 0"
    for row in await cur.fetchall():
        if f"letter-{row['band']}" not in held:
            await _keep(
                conn, user_id, tz, f"letter-{row['band']}", recalled, band=row["band"], limit=5
            )


async def keepsake_ids(conn: AsyncConnection, user_id: str) -> list[str]:
    cur = await conn.execute(
        "select id from public.keepsakes where user_id = %s order by reached_at, id", (user_id,)
    )
    return [row["id"] for row in await cur.fetchall()]


async def list_keepsakes(conn: AsyncConnection, user_id: str, tz: str) -> list[dict[str, Any]]:
    await settle(conn, user_id, tz)
    cur = await conn.execute(
        "select id, words, reached_at, seen_at is not null as seen "
        "from public.keepsakes where user_id = %s",
        (user_id,),
    )
    items = [{**describe(row["id"]), **row} for row in await cur.fetchall()]
    order = ("recalled", "known", "level", "letter")
    return sorted(items, key=lambda item: (order.index(item["kind"]), item["number"]))


async def open_keepsakes(conn: AsyncConnection, user_id: str, target: str) -> dict[str, Any]:
    """Mark one keepsake, or all of them, as seen and pay its coins once."""
    async with conn.transaction():
        cur = await conn.execute(
            "update public.keepsakes set seen_at = now() "
            "where user_id = %s and seen_at is null and (%s = 'all' or id = %s) returning id",
            (user_id, target, target),
        )
        opened = [describe(row["id"]) for row in await cur.fetchall()]
        for item in opened:
            if item["coins"]:
                await award(
                    conn, user_id, f"keepsake:{item['id']}", item["title"], coins=item["coins"]
                )
        return {
            "opened": [item["id"] for item in opened],
            "earned": sum(item["coins"] for item in opened),
            "coins": (await totals(conn, user_id))["coins"],
        }


async def read_letter(conn: AsyncConnection, user_id: str, band: int) -> dict[str, Any] | None:
    cur = await conn.execute(
        "select words, reached_at from public.keepsakes where user_id = %s and id = %s",
        (user_id, f"letter-{band}"),
    )
    row = await cur.fetchone()
    if row is None:
        return None
    letter = await full_item(conn, user_id, letters()[str(band)])
    return {**letter, "words": row["words"], "reached_at": row["reached_at"]}

