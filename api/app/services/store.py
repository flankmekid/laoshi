"""Database helpers shared by the routes. Every user query filters by user_id."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from psycopg import AsyncConnection

from app.schemas import DEFAULT_SETTINGS, UserSettings
from app.services.embeddings import Embedder
from app.services.tokenize import candidate_words, parts_of, segment_text

DEFAULT_NAME = "林月"
DEFAULT_TEACHING_STYLE = {
    "correction_strictness": "inline",
    "pace": 0.5,
    "switch_speed": 0.5,
}


def vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{v:.8f}" for v in values) + "]"


def settings_from_profile(profile: dict[str, Any] | None) -> dict[str, Any]:
    stored = (profile or {}).get("settings") or {}
    merged = {**DEFAULT_SETTINGS, **stored}
    try:
        return UserSettings(**merged).model_dump()
    except Exception:
        return dict(DEFAULT_SETTINGS)


async def ensure_user(conn: AsyncConnection, user_id: str, email: str | None) -> dict[str, Any]:
    """Create profile + default character for an auth user created in the dashboard."""
    display = (email or "").split("@")[0] or None
    async with conn.transaction():
        await conn.execute(
            "insert into public.profiles (user_id, display_name) values (%s, %s) "
            "on conflict (user_id) do nothing",
            (user_id, display),
        )
        await conn.execute(
            "insert into public.characters (user_id, name, personality, teaching_style, active) "
            "select %s, %s, %s, %s::jsonb, true "
            "where not exists (select 1 from public.characters where user_id = %s)",
            (user_id, DEFAULT_NAME, "", json.dumps(DEFAULT_TEACHING_STYLE), user_id),
        )
    row = await conn.execute(
        "select user_id, display_name, avatar_url, created_at, settings "
        "from public.profiles where user_id = %s",
        (user_id,),
    )
    profile = await row.fetchone()
    if profile is None:  # pragma: no cover - insert above should prevent this
        raise RuntimeError("profile could not be created")
    return profile


async def get_profile(conn: AsyncConnection, user_id: str) -> dict[str, Any]:
    row = await conn.execute(
        "select user_id, display_name, avatar_url, created_at, settings "
        "from public.profiles where user_id = %s",
        (user_id,),
    )
    return await row.fetchone() or {}


async def update_profile_settings(
    conn: AsyncConnection, user_id: str, updates: dict[str, Any]
) -> dict[str, Any]:
    profile = await get_profile(conn, user_id)
    merged = {**settings_from_profile(profile), **updates}
    validated = UserSettings(**merged).model_dump()
    await conn.execute(
        "update public.profiles set settings = %s::jsonb where user_id = %s",
        (json.dumps(validated, ensure_ascii=False), user_id),
    )
    return validated


async def get_active_character(
    conn: AsyncConnection, user_id: str, character_id: str | None = None
) -> dict[str, Any]:
    if character_id:
        row = await conn.execute(
            "select id, user_id, name, personality, teaching_style, voice_id, avatar_parts, active, created_at "
            "from public.characters where user_id = %s and id = %s",
            (user_id, character_id),
        )
    else:
        row = await conn.execute(
            "select id, user_id, name, personality, teaching_style, voice_id, avatar_parts, active, created_at "
            "from public.characters where user_id = %s order by active desc, created_at asc limit 1",
            (user_id,),
        )
    character = await row.fetchone()
    if character is None:
        await ensure_user(conn, user_id, None)
        row = await conn.execute(
            "select id, user_id, name, personality, teaching_style, voice_id, avatar_parts, active, created_at "
            "from public.characters where user_id = %s order by active desc, created_at asc limit 1",
            (user_id,),
        )
        character = await row.fetchone()
    if character is None:  # pragma: no cover
        raise RuntimeError("no character is available")
    return character


async def known_word_ids(conn: AsyncConnection, user_id: str) -> set[int]:
    cur = await conn.execute(
        "select word_id from public.user_words where user_id = %s and known", (user_id,)
    )
    return {row["word_id"] for row in await cur.fetchall()}


async def target_words(
    conn: AsyncConnection, user_id: str, end_of_day_utc: datetime, limit: int = 20
) -> list[dict[str, Any]]:
    """Words due today or overdue, the day's target words for the word context."""
    cur = await conn.execute(
        "select w.id, w.hanzi, w.pinyin, w.meanings, w.hsk_band, uw.due, uw.known "
        "from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.due < %s "
        "order by uw.known asc, uw.due asc, w.hsk_band nulls last, w.id asc "
        "limit %s",
        (user_id, end_of_day_utc, limit),
    )
    return list(await cur.fetchall())


async def known_word_context(
    conn: AsyncConnection,
    user_id: str,
    topic: str = "",
    limit: int = 150,
) -> list[dict[str, Any]]:
    """Up to `limit` known words, the ones most relevant to `topic` first."""
    cur = await conn.execute(
        "select w.id, w.hanzi, w.pinyin, w.meanings, w.hsk_band, w.frequency_rank "
        "from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.known",
        (user_id,),
    )
    rows = list(await cur.fetchall())
    terms = _topic_terms(topic)

    def score(row: dict[str, Any]) -> tuple:
        relevance = 0
        haystack = " ".join(row.get("meanings") or []).lower()
        for term in terms:
            if term.isascii():
                if term in haystack:
                    relevance += 2
            elif term in row["hanzi"]:
                relevance += 3
        if topic and row["hanzi"] in topic:
            relevance += 3
        return (
            -relevance,
            row.get("hsk_band") if row.get("hsk_band") is not None else 99,
            row.get("frequency_rank") if row.get("frequency_rank") is not None else 10**9,
            row["id"],
        )

    rows.sort(key=score)
    return rows[:limit]


_STOP = {
    "the", "and", "for", "with", "about", "this", "that", "some", "your", "you",
    "from", "into", "have", "what", "when", "where", "how", "why", "can", "are",
}


def _topic_terms(topic: str) -> list[str]:
    ascii_terms = [
        t for t in re.findall(r"[a-z]{3,}", (topic or "").lower()) if t not in _STOP
    ]
    cjk_terms = re.findall(r"[\u4e00-\u9fff]{2,}", topic or "")
    return ascii_terms + cjk_terms


async def retrieve_memories(
    conn: AsyncConnection,
    user_id: str,
    embedder: Embedder,
    query_text: str,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Top memories by vector similarity plus the most recent ones, de-duplicated.

    Nothing is returned while the learner has memory switched off.
    """
    if not settings_from_profile(await get_profile(conn, user_id))["memory_enabled"]:
        return []
    found: dict[int, dict[str, Any]] = {}

    if query_text.strip():
        try:
            vector = (await embedder.embed([query_text], query=True))[0]
            cur = await conn.execute(
                "select id, kind, content, importance, created_at "
                "from public.memories where user_id = %s and status = 'active' "
                "and embedding is not null "
                "order by embedding <=> %s::vector limit %s",
                (user_id, vector_literal(vector), limit),
            )
            for row in await cur.fetchall():
                found[row["id"]] = row
        except Exception:
            # A failed embedding must not stop a reply; recent memories still work.
            found.clear()

    cur = await conn.execute(
        "select id, kind, content, importance, created_at "
        "from public.memories where user_id = %s and status = 'active' "
        "order by created_at desc limit %s",
        (user_id, max(2, limit - 4)),
    )
    for row in await cur.fetchall():
        found.setdefault(row["id"], row)

    memories = list(found.values())[:limit]
    if memories:
        await conn.execute(
            "update public.memories set last_used = now() where user_id = %s and id = any(%s)",
            (user_id, [m["id"] for m in memories]),
        )
    return memories


async def active_mistakes(
    conn: AsyncConnection, user_id: str, limit: int = 5
) -> list[dict[str, Any]]:
    cur = await conn.execute(
        "select id, category, example, correction, count, last_seen "
        "from public.mistakes where user_id = %s "
        "order by count desc, last_seen desc limit %s",
        (user_id, limit),
    )
    return list(await cur.fetchall())


async def record_mistake(
    conn: AsyncConnection,
    user_id: str,
    category: str,
    example: str = "",
    correction: str = "",
    session_id: str | None = None,
) -> None:
    example = (example or "").strip()[:1000]
    correction = (correction or "").strip()[:1000]
    cur = await conn.execute(
        "update public.mistakes set count = count + 1, last_seen = now() where id = ("
        "  select id from public.mistakes "
        "  where user_id = %s and category = %s and example = %s and correction = %s limit 1"
        ") returning id",
        (user_id, category, example, correction),
    )
    row = await cur.fetchone()
    if row is None:
        cur = await conn.execute(
            "insert into public.mistakes (user_id, category, example, correction) "
            "values (%s, %s, %s, %s) returning id",
            (user_id, category, example, correction),
        )
        row = await cur.fetchone()
    # The link lets a forgotten chat take its mistakes with it.
    await conn.execute(
        "insert into public.mistake_events (user_id, mistake_id, session_id) values (%s, %s, %s)",
        (user_id, row["id"], session_id),
    )


async def word_by_hanzi(
    conn: AsyncConnection, hanzi: str, source_preference: str | None = None
) -> dict[str, Any] | None:
    cur = await conn.execute(
        "select id, hanzi, pinyin, pinyin_numbered, meanings, hsk_band, traditional, "
        "example_zh, example_pinyin, example_en, pos "
        "from public.words where hanzi = %s "
        "order by (hsk_band is null), hsk_band nulls last, id limit 1",
        (hanzi,),
    )
    return await cur.fetchone()


async def segment_with_status(
    conn: AsyncConnection,
    user_id: str,
    text: str,
    target_ids: set[int] | None = None,
    known_ids: set[int] | None = None,
) -> list[dict[str, Any]]:
    """Tokenize `text`, looking up jieba pieces in `words` and grading known/target."""
    words = candidate_words(text)
    pieces = list({part for word in words for part in (word, *parts_of(word))})
    vocab: dict[str, dict[str, Any]] = {}
    if pieces:
        cur = await conn.execute(
            "select distinct on (hanzi) id, hanzi, traditional, pinyin, meanings, hsk_band "
            "from public.words where hanzi = any(%s) "
            "order by hanzi, (hsk_band is null), hsk_band nulls last, id",
            (pieces,),
        )
        for row in await cur.fetchall():
            vocab[row["hanzi"]] = row
    if known_ids is None:
        known_ids = await known_word_ids(conn, user_id)
    targets = target_ids or set()
    return segment_text(text, vocab.get, known_ids=known_ids, target_ids=targets)


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def truncate(text: str, n: int) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 1] + "…"


def parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value))
