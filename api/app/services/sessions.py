"""Session and message helpers."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from psycopg import AsyncConnection

_SESSION_COLUMNS = (
    "id, kind, topic, title, started_at, ended_at, summary, meta, last_extracted_message_id, "
    "mode, opened_by, unread, dismissed_at, rolling_summary, rolling_summary_until, memory_epoch"
)

MESSAGE_COLUMNS = (
    "id, session_id, role, text, translation, tokens, audio_url, expression, extra, "
    "created_at, turn_id, part"
)


async def get_session(
    conn: AsyncConnection, user_id: str, session_id: str
) -> dict[str, Any] | None:
    cur = await conn.execute(
        f"select {_SESSION_COLUMNS} from public.sessions where id = %s and user_id = %s",
        (session_id, user_id),
    )
    return await cur.fetchone()


async def require_session(
    conn: AsyncConnection, user_id: str, session_id: str
) -> dict[str, Any]:
    session = await get_session(conn, user_id, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session not found")
    return session


async def create_session(
    conn: AsyncConnection,
    user_id: str,
    kind: str,
    topic: str | None,
    character_id: str | None,
    meta: dict[str, Any] | None = None,
    *,
    mode: str = "free",
    opened_by: str = "learner",
) -> dict[str, Any]:
    merged = dict(meta or {})
    if character_id:
        merged["character_id"] = str(character_id)
    cur = await conn.execute(
        "insert into public.sessions (user_id, kind, topic, meta, mode, opened_by, unread) "
        "values (%s, %s, %s, %s::jsonb, %s, %s, %s) "
        f"returning {_SESSION_COLUMNS}",
        (user_id, kind, topic, _json(merged), mode, opened_by, opened_by == "teacher"),
    )
    return await cur.fetchone()


async def insert_message(
    conn: AsyncConnection,
    user_id: str,
    session_id: str,
    role: str,
    text: str,
    *,
    tokens: list[dict] | None = None,
    audio_url: str | None = None,
    translation: str | None = None,
    expression: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cur = await conn.execute(
        "insert into public.messages "
        "(user_id, session_id, role, text, translation, tokens, audio_url, expression, extra) "
        "values (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s::jsonb) "
        "returning id, role, text, translation, tokens, audio_url, expression, extra, "
        "created_at, session_id",
        (
            user_id,
            session_id,
            role,
            text,
            translation,
            _json(tokens or []),
            audio_url,
            expression,
            _json(extra or {}),
        ),
    )
    return await cur.fetchone()


async def transcript(
    conn: AsyncConnection, session_id: str, max_chars: int = 14000
) -> str:
    cur = await conn.execute(
        "select role, text, extra from public.messages where session_id = %s order by id",
        (session_id,),
    )
    lines: list[str] = []
    for row in await cur.fetchall():
        extra = row["extra"] or {}
        label = "learner" if row["role"] == "user" else "teacher"
        kind = extra.get("type")
        if kind == "practice_prompt":
            label = "teacher (practice prompt)"
        elif kind == "practice_grade":
            label = "teacher (practice feedback)"
        elif kind == "review_reaction":
            label = "teacher (flashcard reaction)"
        text = (row["text"] or "").strip()
        if not text:
            continue
        lines.append(f"{label}: {text}")
    joined = "\n".join(lines)
    if len(joined) > max_chars:
        joined = joined[-max_chars:]
    return joined


async def learner_text(conn: AsyncConnection, session_id: str) -> str:
    """Only what the learner wrote. Correction quotes are checked against this."""
    cur = await conn.execute(
        "select text from public.messages where session_id = %s and role = 'user' order by id",
        (session_id,),
    )
    return "\n".join(row["text"] for row in await cur.fetchall())


def session_public(session: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(session["id"]),
        **{
            key: session[key]
            for key in (
                "kind", "mode", "opened_by", "unread", "topic", "title", "started_at",
                "ended_at", "summary",
            )
        },
        "meta": session["meta"] or {},
    }


def message_public(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "session_id": str(row.get("session_id")) if row.get("session_id") else None,
        "role": row["role"],
        "text": row["text"],
        "translation": row.get("translation"),
        "tokens": row.get("tokens") or [],
        "audio_url": row.get("audio_url"),
        "expression": row.get("expression"),
        "extra": row.get("extra") or {},
        "created_at": row.get("created_at"),
        "turn_id": str(row["turn_id"]) if row.get("turn_id") else None,
        "part": row.get("part") or 0,
    }


def _json(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)
