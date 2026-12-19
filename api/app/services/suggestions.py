"""Words that chat suggests for the deck.

A word becomes a candidate when the learner looks it up or keeps meeting it. Each
study day the strongest candidates fill the chat limit. The learner approves,
skips, or undoes the decision. Notebook saves are separate and never land here.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from psycopg import AsyncConnection

from app.services.serializers import word_public

MIN_ENCOUNTERS = 3


async def note_words(
    conn: AsyncConnection,
    user_id: str,
    word_ids: list[int],
    *,
    session_id: str | None = None,
    context: str = "",
    lookup: bool = False,
) -> None:
    """Count one encounter per word. Words already in the deck are ignored."""
    for word_id in sorted(set(word_ids)):
        await conn.execute(
            "insert into public.word_suggestions "
            "(user_id, word_id, session_id, context, encounters, lookups) "
            "select %(user)s, %(word)s, %(session)s, %(context)s, 1, %(lookups)s "
            "where not exists (select 1 from public.user_words "
            "                  where user_id = %(user)s and word_id = %(word)s) "
            "on conflict (user_id, word_id) do update set "
            "encounters = word_suggestions.encounters + 1, "
            "lookups = word_suggestions.lookups + excluded.lookups, "
            "context = case when excluded.context <> '' then excluded.context "
            "               else word_suggestions.context end, "
            "session_id = coalesce(excluded.session_id, word_suggestions.session_id), "
            "last_seen = now()",
            {
                "user": user_id,
                "word": word_id,
                "session": session_id,
                "context": context[:300],
                "lookups": int(lookup),
            },
        )


async def daily_suggestions(
    conn: AsyncConnection, user_id: str, day: date, limit: int
) -> list[dict[str, Any]]:
    """Fill today's slots once, then return today's list with its decisions."""
    async with conn.transaction():
        await conn.execute(
            "select 1 from public.profiles where user_id = %s for update", (user_id,)
        )
        # Yesterday's undecided words compete again instead of piling up.
        await conn.execute(
            "update public.word_suggestions set status = 'candidate', study_day = null "
            "where user_id = %s and status = 'suggested' and study_day < %s",
            (user_id, day),
        )
        cur = await conn.execute(
            "select count(*) as n from public.word_suggestions "
            "where user_id = %s and study_day = %s",
            (user_id, day),
        )
        free = limit - int((await cur.fetchone())["n"])
        if free > 0:
            await conn.execute(
                "update public.word_suggestions set status = 'suggested', study_day = %s "
                "where id in (select s.id from public.word_suggestions s "
                "  join public.words w on w.id = s.word_id "
                "  where s.user_id = %s and s.status = 'candidate' "
                "  and (s.lookups > 0 or s.encounters >= %s) "
                "  and not exists (select 1 from public.user_words uw "
                "                  where uw.user_id = s.user_id and uw.word_id = s.word_id) "
                "  order by s.lookups desc, s.encounters desc, w.frequency_rank nulls last, s.id "
                "  limit %s)",
                (day, user_id, MIN_ENCOUNTERS, free),
            )
    cur = await conn.execute(
        "select s.id as suggestion_id, s.status, s.context, s.encounters, s.lookups, "
        "s.session_id, w.* from public.word_suggestions s "
        "join public.words w on w.id = s.word_id "
        "where s.user_id = %s and s.study_day = %s order by s.lookups desc, s.id",
        (user_id, day),
    )
    return [
        {
            "id": row["suggestion_id"],
            "status": row["status"],
            "context": row["context"],
            "encounters": row["encounters"],
            "lookups": row["lookups"],
            "session_id": str(row["session_id"]) if row["session_id"] else None,
            "word": word_public(row),
        }
        for row in await cur.fetchall()
    ]


async def decide(
    conn: AsyncConnection, user_id: str, suggestion_id: int, action: str
) -> str | None:
    """Approve, skip or undo. Returns the new status, or None when it does not exist."""
    async with conn.transaction():
        cur = await conn.execute(
            "select * from public.word_suggestions where id = %s and user_id = %s for update",
            (suggestion_id, user_id),
        )
        row = await cur.fetchone()
        if row is None:
            return None
        created = row["created_card"]
        status = {"approve": "approved", "skip": "skipped", "undo": "suggested"}[action]
        if action == "approve" and row["status"] != "approved":
            cur = await conn.execute(
                "insert into public.user_words (user_id, word_id, added_from) "
                "values (%s, %s, 'chat') on conflict (user_id, word_id) do nothing returning id",
                (user_id, row["word_id"]),
            )
            created = await cur.fetchone() is not None
        elif action != "approve" and created:
            # Undo removes only the card this suggestion made, and only while it is unused.
            await conn.execute(
                "delete from public.user_words "
                "where user_id = %s and word_id = %s and reps = 0 and added_from = 'chat'",
                (user_id, row["word_id"]),
            )
            created = False
        await conn.execute(
            "update public.word_suggestions set status = %s, created_card = %s, "
            "decided_at = case when %s = 'suggested' then null else now() end where id = %s",
            (status, created, status, suggestion_id),
        )
    return status
