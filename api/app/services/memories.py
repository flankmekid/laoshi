"""Inspect, edit and forget long-term memories."""

from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection

from app.services.embeddings import Embedder
from app.services.store import vector_literal

_COLUMNS = (
    "m.id, m.kind, m.content, m.importance, m.sensitive, m.status, m.attribution, "
    "m.created_at, m.updated_at, m.session_id, m.source_message_ids, s.title as session_title"
)


async def list_memories(conn: AsyncConnection, user_id: str) -> list[dict[str, Any]]:
    cur = await conn.execute(
        f"select {_COLUMNS}, (select left(x.text, 240) from public.messages x "
        "  where x.id = m.source_message_ids[1] and x.user_id = m.user_id) as source_text "
        "from public.memories m left join public.sessions s on s.id = m.session_id "
        "where m.user_id = %s order by (m.status = 'pending') desc, m.created_at desc",
        (user_id,),
    )
    return [
        {**row, "session_id": str(row["session_id"]) if row["session_id"] else None}
        for row in await cur.fetchall()
    ]


async def update_memory(
    conn: AsyncConnection,
    embedder: Embedder,
    user_id: str,
    memory_id: int,
    *,
    content: str | None,
    approve: bool,
) -> bool:
    if content is not None:
        vector = (await embedder.embed([content]))[0]
        cur = await conn.execute(
            "update public.memories set content = %s, embedding = %s::vector, "
            "attribution = 'edited', updated_at = now() "
            "where id = %s and user_id = %s returning 1",
            (content, vector_literal(vector), memory_id, user_id),
        )
        if await cur.fetchone() is None:
            return False
    if approve:
        cur = await conn.execute(
            "update public.memories set status = 'active', updated_at = now() "
            "where id = %s and user_id = %s returning 1",
            (memory_id, user_id),
        )
        return await cur.fetchone() is not None
    return True


async def forget_memory(conn: AsyncConnection, user_id: str, memory_id: int) -> bool:
    """Delete a fact and stop its source messages from producing it again."""
    async with conn.transaction():
        cur = await conn.execute(
            "select session_id from public.memories where id = %s and user_id = %s",
            (memory_id, user_id),
        )
        row = await cur.fetchone()
        if row is None:
            return False
        # Session first, then memory: the same lock order as extraction.
        if row["session_id"]:
            await conn.execute(
                "update public.sessions set memory_epoch = memory_epoch + 1, "
                "rolling_summary = null, rolling_summary_until = 0 where id = %s",
                (row["session_id"],),
            )
        cur = await conn.execute(
            "delete from public.memories where id = %s and user_id = %s "
            "returning source_message_ids",
            (memory_id, user_id),
        )
        deleted = await cur.fetchone()
        if deleted is None:
            return False
        await conn.execute(
            "update public.messages set memory_excluded = true "
            "where user_id = %s and id = any(%s)",
            (user_id, deleted["source_message_ids"]),
        )
    return True


async def forget_all(conn: AsyncConnection, user_id: str) -> int:
    """Delete every memory. Existing messages are never read for facts again."""
    async with conn.transaction():
        await conn.execute(
            "update public.sessions s set memory_epoch = memory_epoch + 1, "
            "last_extracted_message_id = greatest(coalesce(last_extracted_message_id, 0), "
            "  coalesce((select max(m.id) from public.messages m where m.session_id = s.id), 0)) "
            "where user_id = %s",
            (user_id,),
        )
        cur = await conn.execute("delete from public.memories where user_id = %s", (user_id,))
    return cur.rowcount


async def delete_chat(
    conn: AsyncConnection, user_id: str, session_id: str, *, forget: bool
) -> tuple[bool, list[str]]:
    """Delete a chat, and what was learned from it when ``forget`` is set.

    Returns whether it existed and the audio files that belonged to its messages.
    """
    async with conn.transaction():
        cur = await conn.execute(
            "select 1 from public.sessions where id = %s and user_id = %s and kind = 'chat' "
            "for update",
            (session_id, user_id),
        )
        if await cur.fetchone() is None:
            return False, []
        cur = await conn.execute(
            "select audio_url from public.messages "
            "where session_id = %s and audio_url is not null",
            (session_id,),
        )
        audio = [row["audio_url"].rsplit("/", 1)[-1] for row in await cur.fetchall()]
        if forget:
            await conn.execute(
                "delete from public.memories where user_id = %s and session_id = %s",
                (user_id, session_id),
            )
            await conn.execute(
                "update public.mistakes m set count = m.count - e.n from ("
                "  select mistake_id, count(*) as n from public.mistake_events "
                "  where user_id = %s and session_id = %s group by mistake_id) e "
                "where m.id = e.mistake_id",
                (user_id, session_id),
            )
            await conn.execute(
                "delete from public.mistakes where user_id = %s and count <= 0", (user_id,)
            )
            await conn.execute(
                "delete from public.word_suggestions where user_id = %s and session_id = %s "
                "and status in ('candidate', 'suggested')",
                (user_id, session_id),
            )
            await conn.execute(
                "update public.word_suggestions set context = '' "
                "where user_id = %s and session_id = %s",
                (user_id, session_id),
            )
        await conn.execute("delete from public.sessions where id = %s", (session_id,))
    return True, audio
