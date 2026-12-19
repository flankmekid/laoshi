"""Long-term memory extraction from chats.

A chat is read in bounded chunks. Each chunk commits its facts together with the
cursor, so a crash repeats at most one chunk and a long backlog is never skipped.
Facts must point at the learner's own messages. The commit takes the session row
lock and checks the cursor and the memory epoch, so a chat that was deleted or
partly forgotten while the model was reading cannot bring its facts back.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from psycopg import AsyncConnection

from app.schemas import MemoryItem, MistakeItem, SessionExtraction
from app.services.corrections import quote_is_from_student
from app.services.embeddings import Embedder
from app.services.llm import LLMClient
from app.services.prompts import mode_extraction
from app.services.store import record_mistake, vector_literal

log = logging.getLogger("laoshi.extraction")

IDLE_MINUTES = 30
SWEEP_LIMIT = 20
CHUNK_CHARS = 12_000
# Unanswered consent questions are dropped instead of being kept around.
PENDING_DAYS = 7

# A second check behind the model's own flag. False positives only cost one question.
_SENSITIVE = re.compile(
    r"\b(?:lives?|living|based|moved|from|born) (?:in|at|to|near)\b|\b(?:home ?town|address|"
    r"universit|college|campus|school|employer|works? (?:at|for)|salary|debt|income|"
    r"illness|diagnos|depress|anxi|medic|disab|pregnan|church|religio|muslim|christian|"
    r"jewish|atheis|gay|lesbian|bisexual|trans(?:gender)?\b|politic|votes?\b|immigra|visa\b|"
    r"passport|divorc|phone|e-?mail)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ExtractionRun:
    processed_messages: int = 0
    memories_saved: int = 0
    summaries: list[str] = field(default_factory=list)


def normalize_memory(content: str | None) -> str:
    return " ".join((content or "").strip().split()).casefold()


def unique_memories(
    existing_contents: Iterable[str], memories: Iterable[MemoryItem]
) -> list[MemoryItem]:
    """Drop empty and duplicate memories, comparing after whitespace/case folding."""
    seen = {key for content in existing_contents if (key := normalize_memory(content))}
    unique: list[MemoryItem] = []
    for memory in memories:
        key = normalize_memory(memory.content)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(memory)
    return unique


def chunk_messages(
    rows: Iterable[dict[str, Any]], max_chars: int = CHUNK_CHARS
) -> list[list[dict[str, Any]]]:
    """Consecutive messages in groups of at most ``max_chars``. No message is dropped."""
    chunks: list[list[dict[str, Any]]] = []
    size = 0
    for row in rows:
        length = len(row["text"] or "")
        if not chunks or size + length > max_chars:
            chunks.append([])
            size = 0
        chunks[-1].append(row)
        size += length
    return chunks


def labelled_transcript(rows: Iterable[dict[str, Any]], max_chars: int = CHUNK_CHARS) -> str:
    """One numbered line per message, so facts can name the lines that state them."""
    lines = []
    for row in rows:
        text = " ".join((row["text"] or "").split())[:max_chars]
        if text and not row.get("memory_excluded"):
            lines.append(f"[m{row['id']}] {'learner' if row['role'] == 'user' else 'teacher'}: {text}")
    return "\n".join(lines)


def attributable(
    extraction: SessionExtraction, rows: Iterable[dict[str, Any]]
) -> tuple[list[MemoryItem], list[MistakeItem]]:
    """Keep only facts and mistakes that the learner's own messages support."""
    learner = {
        int(row["id"]): row["text"]
        for row in rows
        if row["role"] == "user" and not row.get("memory_excluded")
    }
    memories = []
    for memory in extraction.memories:
        sources = [source for source in memory.sources if source in learner]
        if sources:
            memories.append(
                memory.model_copy(
                    update={
                        "sources": sources,
                        "sensitive": memory.sensitive or bool(_SENSITIVE.search(memory.content)),
                    }
                )
            )
    mistakes = [
        mistake
        for mistake in extraction.mistakes
        if mistake.correction
        and quote_is_from_student(mistake.example, learner.get(mistake.source or 0, ""))
    ]
    return memories, mistakes


def is_idle(last_message_at: datetime | None, now: datetime, minutes: int = IDLE_MINUTES) -> bool:
    if last_message_at is None:
        return False
    return now - last_message_at >= timedelta(minutes=minutes)


async def extract_session(
    conn: AsyncConnection,
    *,
    llm: LLMClient,
    embedder: Embedder,
    user_id: str,
    session_id: str,
    memory_enabled: bool = True,
    model: str | None = None,
) -> ExtractionRun:
    """Read everything after the session's cursor, one committed chunk at a time."""
    cur = await conn.execute(
        "select memory_epoch, coalesce(last_extracted_message_id, 0) as cursor "
        "from public.sessions where id = %s and user_id = %s",
        (session_id, user_id),
    )
    session = await cur.fetchone()
    if session is None:
        return ExtractionRun()
    cursor, epoch = session["cursor"], session["memory_epoch"]
    cur = await conn.execute(
        "select id, role, text, memory_excluded from public.messages "
        "where session_id = %s and id > %s order by id",
        (session_id, cursor),
    )
    rows = await cur.fetchall()
    if not memory_enabled:
        # Messages sent while memory is off must not be read if it is turned on later.
        if rows:
            await _commit(conn, embedder, user_id, session_id, epoch, cursor, rows[-1]["id"], [], [])
        return ExtractionRun(len(rows))

    processed = saved = 0
    summaries: list[str] = []
    for chunk in chunk_messages(rows):
        transcript = labelled_transcript(chunk)
        memories: list[MemoryItem] = []
        mistakes: list[MistakeItem] = []
        if any(row["role"] == "user" for row in chunk) and transcript:
            extraction = await llm.complete_json(
                [
                    {"role": "system", "content": mode_extraction()},
                    {"role": "user", "content": transcript},
                ],
                SessionExtraction,
                temperature=0.2,
                max_tokens=1400,
                model=model,
            )
            memories, mistakes = attributable(extraction, chunk)
            if extraction.summary:
                summaries.append(extraction.summary)
        stored = await _commit(
            conn, embedder, user_id, session_id, epoch, cursor, chunk[-1]["id"], memories, mistakes
        )
        if stored is None:
            log.info("session %s changed during extraction; result discarded", session_id)
            break
        cursor = chunk[-1]["id"]
        processed += len(chunk)
        saved += stored
    return ExtractionRun(processed, saved, summaries)


async def _commit(
    conn: AsyncConnection,
    embedder: Embedder,
    user_id: str,
    session_id: str,
    epoch: int,
    cursor: int,
    new_cursor: int,
    memories: list[MemoryItem],
    mistakes: list[MistakeItem],
) -> int | None:
    """Store one chunk and move the cursor. None means the chat changed meanwhile."""
    vectors: list[list[float] | None] = [None] * len(memories)
    if memories:
        try:
            vectors = list(await embedder.embed([m.content for m in memories]))
        except Exception:  # noqa: BLE001 - recent memories still work without vectors
            log.exception("memory embedding failed; storing without vectors")
    by_content = {m.content: vector for m, vector in zip(memories, vectors)}
    async with conn.transaction():
        cur = await conn.execute(
            "select 1 from public.sessions where id = %s and user_id = %s and memory_epoch = %s "
            "and coalesce(last_extracted_message_id, 0) = %s for update",
            (session_id, user_id, epoch, cursor),
        )
        if await cur.fetchone() is None:
            return None
        cur = await conn.execute(
            "select content from public.memories where user_id = %s", (user_id,)
        )
        unique = unique_memories([row["content"] for row in await cur.fetchall()], memories)
        for memory in unique:
            vector = by_content[memory.content]
            await conn.execute(
                "insert into public.memories (user_id, kind, content, importance, embedding, "
                "session_id, source_message_ids, sensitive, status, attribution) "
                "values (%s, %s, %s, %s, %s::vector, %s, %s, %s, %s, 'learner')",
                (
                    user_id,
                    memory.kind,
                    memory.content.strip()[:2000],
                    memory.importance,
                    vector_literal(vector) if vector else None,
                    session_id,
                    memory.sources,
                    memory.sensitive,
                    "pending" if memory.sensitive else "active",
                ),
            )
        for mistake in mistakes:
            await record_mistake(
                conn, user_id, mistake.category, mistake.example, mistake.correction, session_id
            )
        await conn.execute(
            "update public.sessions set last_extracted_message_id = %s where id = %s",
            (new_cursor, session_id),
        )
    return len(unique)


async def inactive_chat_sessions(
    conn: AsyncConnection,
    *,
    now: datetime,
    minutes: int = IDLE_MINUTES,
    limit: int = SWEEP_LIMIT,
) -> list[dict[str, Any]]:
    cur = await conn.execute(
        "select s.id, s.user_id from public.sessions s "
        "join lateral ("
        "  select max(m.id) as id, max(m.created_at) as created_at "
        "  from public.messages m "
        "  where m.session_id = s.id and m.role in ('user', 'assistant')"
        ") latest on true "
        "where s.kind = 'chat' "
        "  and latest.id > coalesce(s.last_extracted_message_id, 0) "
        "  and latest.created_at <= %s "
        "order by s.id limit %s",
        (now - timedelta(minutes=minutes), limit),
    )
    return list(await cur.fetchall())


async def drop_unanswered(conn: AsyncConnection) -> None:
    """Delete sensitive facts the learner never agreed to keep."""
    await conn.execute(
        "delete from public.memories where status = 'pending' "
        "and created_at < now() - make_interval(days => %s)",
        (PENDING_DAYS,),
    )
