"""Incremental chat memory extraction (persistent chats).

Each run sends only messages after ``sessions.last_extracted_message_id`` and
advances the marker afterward. Reopened chats therefore never re-extract the
same messages. The marker is per session; memories are still de-duplicated by
normalized content as a second safety net.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Iterable

from psycopg import AsyncConnection

from app.schemas import MemoryItem, SessionExtraction
from app.services.embeddings import Embedder
from app.services.llm import LLMClient
from app.services.prompts import mode_extraction
from app.services.store import record_mistake, vector_literal
from app.timeutil import utcnow

log = logging.getLogger("laoshi.extraction")

IDLE_MINUTES = 30
SWEEP_SECONDS = 60
SWEEP_LIMIT = 20


@dataclass(frozen=True)
class ExtractionRun:
    processed_messages: int
    last_message_id: int | None
    memories_saved: int
    extraction: SessionExtraction | None = None


def messages_after(
    rows: Iterable[dict[str, Any]], last_message_id: int | None
) -> list[dict[str, Any]]:
    threshold = int(last_message_id or 0)
    return [row for row in rows if int(row["id"]) > threshold]


def normalize_memory(content: str | None) -> str:
    return " ".join((content or "").strip().split()).casefold()


def unique_memories(
    existing_contents: Iterable[str], memories: Iterable[MemoryItem]
) -> list[MemoryItem]:
    """Drop empty and duplicate memories, comparing after whitespace/case folding."""
    seen = {normalize_memory(content) for content in existing_contents if normalize_memory(content)}
    unique: list[MemoryItem] = []
    for memory in memories:
        content = (memory.content or "").strip()
        key = normalize_memory(content)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(memory)
    return unique


def transcript_from_messages(
    rows: Iterable[dict[str, Any]], max_chars: int = 14000
) -> str:
    lines: list[str] = []
    for row in rows:
        extra = row.get("extra") or {}
        label = row.get("role", "user")
        kind = extra.get("type")
        if kind == "practice_prompt":
            label = "assistant (practice prompt)"
        elif kind == "practice_grade":
            label = "assistant (practice feedback)"
        elif kind == "review_reaction":
            label = "assistant (flashcard reaction)"
        text = (row.get("text") or "").strip()
        if not text:
            continue
        lines.append(f"{label}: {text}")
    joined = "\n".join(lines)
    if len(joined) > max_chars:
        joined = joined[-max_chars:]
    return joined


def is_idle(last_message_at: datetime | None, now: datetime, minutes: int = IDLE_MINUTES) -> bool:
    if last_message_at is None:
        return False
    return now - last_message_at >= timedelta(minutes=minutes)


async def _store_extraction(
    conn: AsyncConnection,
    embedder: Embedder,
    user_id: str,
    extraction: SessionExtraction,
) -> int:
    usable = [m for m in extraction.memories if (m.content or "").strip()][:20]
    if usable:
        cur = await conn.execute(
            "select content from public.memories where user_id = %s",
            (user_id,),
        )
        existing = [row["content"] for row in await cur.fetchall()]
        unique = unique_memories(existing, usable)
    else:
        unique = []
    vectors: list[list[float] | None]
    if unique:
        try:
            vectors = list(await embedder.embed([m.content for m in unique]))
        except Exception:  # noqa: BLE001
            log.exception("memory embedding failed; storing without vectors")
            vectors = [None] * len(unique)
    else:
        vectors = []
    for memory, vector in zip(unique, vectors):
        await conn.execute(
            "insert into public.memories (user_id, kind, content, importance, embedding) "
            "values (%s, %s, %s, %s, %s::vector)",
            (
                user_id,
                memory.kind,
                memory.content.strip()[:2000],
                memory.importance,
                vector_literal(vector) if vector else None,
            ),
        )
    for mistake in extraction.mistakes:
        if mistake.example or mistake.correction:
            await record_mistake(
                conn,
                user_id,
                mistake.category,
                mistake.example,
                mistake.correction,
            )
    return len(unique)


async def extract_session_increment(
    conn: AsyncConnection,
    *,
    llm: LLMClient,
    embedder: Embedder,
    user_id: str,
    session_id: str,
    last_extracted_message_id: int | None,
    model: str | None = None,
    up_to_message_id: int | None = None,
) -> ExtractionRun:
    if up_to_message_id is None:
        cur = await conn.execute(
            "select id, role, text, extra from public.messages "
            "where session_id = %s and id > %s order by id",
            (session_id, int(last_extracted_message_id or 0)),
        )
    else:
        cur = await conn.execute(
            "select id, role, text, extra from public.messages "
            "where session_id = %s and id > %s and id <= %s order by id",
            (session_id, int(last_extracted_message_id or 0), int(up_to_message_id)),
        )
    rows = list(await cur.fetchall())
    if not rows:
        return ExtractionRun(0, last_extracted_message_id, 0)
    last_id = max(int(row["id"]) for row in rows)
    text = transcript_from_messages(rows)
    if not text.strip():
        await conn.execute(
            "update public.sessions set last_extracted_message_id = %s "
            "where id = %s and user_id = %s",
            (last_id, session_id, user_id),
        )
        return ExtractionRun(len(rows), last_id, 0)
    extraction = await llm.complete_json(
        [
            {"role": "system", "content": mode_extraction()},
            {"role": "user", "content": text},
        ],
        SessionExtraction,
        temperature=0.3,
        max_tokens=1400,
        model=model,
    )
    async with conn.transaction():
        saved = await _store_extraction(conn, embedder, user_id, extraction)
        await conn.execute(
            "update public.sessions set last_extracted_message_id = %s "
            "where id = %s and user_id = %s",
            (last_id, session_id, user_id),
        )
    return ExtractionRun(len(rows), last_id, saved, extraction)


async def inactive_chat_sessions(
    conn: AsyncConnection,
    *,
    now: datetime,
    minutes: int = IDLE_MINUTES,
    limit: int = SWEEP_LIMIT,
) -> list[dict[str, Any]]:
    cutoff = now - timedelta(minutes=minutes)
    cur = await conn.execute(
        "select s.id, s.user_id, s.last_extracted_message_id, "
        "       latest.id as latest_message_id "
        "from public.sessions s "
        "join lateral ("
        "  select max(m.id) as id, max(m.created_at) as created_at "
        "  from public.messages m "
        "  where m.session_id = s.id and m.role in ('user', 'assistant')"
        ") latest on true "
        "where s.kind = 'chat' "
        "  and latest.id is not null "
        "  and latest.id > coalesce(s.last_extracted_message_id, 0) "
        "  and latest.created_at <= %s "
        "order by s.id limit %s",
        (cutoff, limit),
    )
    return list(await cur.fetchall())


async def extraction_sweep(
    app,
    *,
    now: datetime | None = None,
    minutes: int = IDLE_MINUTES,
) -> int:
    """Extract every inactive chat with unprocessed messages. Returns the run count."""
    llm = getattr(app.state, "llm", None)
    if llm is None:
        return 0
    embedder = getattr(app.state, "embedder", None)
    if embedder is None:
        return 0
    now = now or utcnow()
    processed = 0
    async with app.state.db.pool.connection() as conn:
        rows = await inactive_chat_sessions(conn, now=now, minutes=minutes)
        for row in rows:
            try:
                await extract_session_increment(
                    conn,
                    llm=llm,
                    embedder=embedder,
                    user_id=str(row["user_id"]),
                    session_id=str(row["id"]),
                    last_extracted_message_id=row.get("last_extracted_message_id"),
                    up_to_message_id=row.get("latest_message_id"),
                )
                processed += 1
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                log.exception("background memory extraction failed for session %s", row["id"])
    return processed


async def extraction_worker(
    app,
    *,
    interval_seconds: float = SWEEP_SECONDS,
    minutes: int = IDLE_MINUTES,
) -> None:
    while True:
        try:
            await extraction_sweep(app, minutes=minutes)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            log.exception("background extraction sweep failed")
        await asyncio.sleep(interval_seconds)
