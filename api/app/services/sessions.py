"""Session and message helpers."""

from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection

_SESSION_COLUMNS = (
    "id, kind, topic, title, started_at, ended_at, summary, meta, last_extracted_message_id"
)


async def get_session(
    conn: AsyncConnection, user_id: str, session_id: str
) -> dict[str, Any] | None:
    cur = await conn.execute(
        f"select {_SESSION_COLUMNS} from public.sessions where id = %s and user_id = %s",
        (session_id, user_id),
    )
    return await cur.fetchone()


async def create_session(
    conn: AsyncConnection,
    user_id: str,
    kind: str,
    topic: str | None,
    character_id: str | None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    merged = dict(meta or {})
    if character_id:
        merged["character_id"] = str(character_id)
    cur = await conn.execute(
        "insert into public.sessions (user_id, kind, topic, meta) values (%s, %s, %s, %s::jsonb) "
        f"returning {_SESSION_COLUMNS}",
        (user_id, kind, topic, _json(merged)),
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


async def history_for_prompt(
    conn: AsyncConnection, session_id: str, limit: int = 10
) -> list[dict[str, str]]:
    cur = await conn.execute(
        "select role, text from ("
        "  select id, role, text from public.messages "
        "  where session_id = %s and role in ('user', 'assistant') "
        "  order by id desc limit %s"
        ") t order by id",
        (session_id, limit),
    )
    return [{"role": row["role"], "content": row["text"]} for row in await cur.fetchall()]


async def message_count(conn: AsyncConnection, session_id: str) -> int:
    cur = await conn.execute(
        "select count(*) as n from public.messages where session_id = %s",
        (session_id,),
    )
    return int((await cur.fetchone())["n"])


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
        label = row["role"]
        kind = extra.get("type")
        if kind == "practice_prompt":
            label = "assistant (practice prompt)"
        elif kind == "practice_grade":
            label = "assistant (practice feedback)"
        elif kind == "review_reaction":
            label = "assistant (flashcard reaction)"
        text = (row["text"] or "").strip()
        if not text:
            continue
        lines.append(f"{label}: {text}")
    joined = "\n".join(lines)
    if len(joined) > max_chars:
        joined = joined[-max_chars:]
    return joined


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
    }


def _json(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)
