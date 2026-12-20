"""Apply one event from a device outbox. Every event is safe to send twice."""

from __future__ import annotations

import json
from typing import Any

from psycopg import AsyncConnection

from app.schemas import AttemptIn, InkPieceIn, LessonStepIn, NotebookIn, SyncEvent
from app.services.content import lessons, step_index, step_results
from app.services.learning import Evidence, ReviewWrite, save_attempt, save_review
from app.services.store import word_by_hanzi
from app.services.suggestions import note_words
from app.services.words import add_words


async def apply_event(
    conn: AsyncConnection, user_id: str, event: SyncEvent, settings: dict[str, Any]
) -> ReviewWrite:
    if event.review:
        return await save_review(
            conn,
            user_id,
            user_word_id=event.review.user_word_id,
            rating=event.review.rating,
            version=event.review.version,
            duration_ms=event.review.duration_ms,
            event_id=event.event_id,
            occurred_at=event.occurred_at,
            settings=settings,
        )
    if event.attempt:
        return await _attempt(conn, user_id, event, event.attempt, settings)
    if event.lesson:
        return await _lesson(conn, user_id, event.lesson)
    if event.ink:
        return await _ink(conn, user_id, event.ink, event)
    if event.notebook:
        return await save_note(conn, user_id, event.notebook, event.event_id)
    await add_words(conn, user_id, event.deck.items, event.deck.added_from)
    return ReviewWrite("applied")


async def _attempt(
    conn: AsyncConnection,
    user_id: str,
    event: SyncEvent,
    attempt: AttemptIn,
    settings: dict[str, Any],
) -> ReviewWrite:
    word_id = attempt.word_id
    if word_id is None and attempt.hanzi:
        word = await word_by_hanzi(conn, attempt.hanzi)
        word_id = word["id"] if word else None
    elif word_id is not None:
        cur = await conn.execute("select 1 from public.words where id = %s", (word_id,))
        if await cur.fetchone() is None:
            return ReviewWrite("missing")
    if word_id is None and attempt.skill != "handwriting":
        return ReviewWrite("missing")
    session_id = None
    if attempt.session_id:
        cur = await conn.execute(
            "select id from public.sessions where id = %s and user_id = %s",
            (attempt.session_id, user_id),
        )
        row = await cur.fetchone()
        session_id = str(row["id"]) if row else None
    write = await save_attempt(
        conn,
        user_id,
        Evidence(
            skill=attempt.skill,
            source=attempt.source,
            result=attempt.result,
            assistance=attempt.assistance,
            rating=attempt.rating,
            word_id=word_id,
            character=attempt.character,
            duration_ms=attempt.duration_ms,
            session_id=session_id,
            event_id=event.event_id,
            occurred_at=event.occurred_at,
        ),
        settings=settings,
        version=attempt.version,
    )
    if write.status == "applied" and attempt.source == "lookup":
        await note_words(
            conn, user_id, [word_id], session_id=session_id, context=attempt.context, lookup=True
        )
    return write


async def _lesson(conn: AsyncConnection, user_id: str, body: LessonStepIn) -> ReviewWrite:
    lesson = lessons().get(body.lesson_id)
    if lesson is None:
        return ReviewWrite("missing")
    index = step_index(lesson, body.step, body.step_id)
    cur = await conn.execute(
        "select step, step_id from public.lesson_progress "
        "where user_id = %s and lesson_id = %s for update",
        (user_id, body.lesson_id),
    )
    if saved := await cur.fetchone():
        index = max(index, step_index(lesson, saved["step"], saved["step_id"]))
    # Progress only moves forward, so an old device cannot undo a finished lesson.
    await conn.execute(
        "insert into public.lesson_progress "
        "(user_id, lesson_id, status, step, step_id, results, completed_at) "
        "values (%(user)s, %(lesson)s, %(status)s, %(step)s, %(step_id)s, %(results)s::jsonb, "
        "        case when %(status)s = 'complete' then now() end) "
        "on conflict (user_id, lesson_id) do update set "
        "status = case when lesson_progress.status = 'complete' then 'complete' "
        "              else excluded.status end, "
        "step = excluded.step, step_id = excluded.step_id, "
        "results = lesson_progress.results || excluded.results, updated_at = now(), "
        "completed_at = coalesce(lesson_progress.completed_at, excluded.completed_at)",
        {
            "user": user_id,
            "lesson": body.lesson_id,
            "status": body.status,
            "step": index,
            "step_id": lesson["steps"][index]["id"],
            "results": json.dumps(step_results(lesson, body.results)),
        },
    )
    return ReviewWrite("applied")


async def _ink(
    conn: AsyncConnection, user_id: str, body: InkPieceIn, event: SyncEvent
) -> ReviewWrite:
    cur = await conn.execute(
        "insert into public.ink_pieces (id, user_id, mode, text, strokes, settings, created_at) "
        "values (%s, %s, %s, %s, %s::jsonb, %s::jsonb, least(%s, now())) "
        "on conflict (id) do nothing returning 1",
        (
            body.id,
            user_id,
            body.mode,
            body.text,
            json.dumps(body.strokes),
            json.dumps(body.settings),
            event.occurred_at,
        ),
    )
    return ReviewWrite("applied" if await cur.fetchone() else "duplicate")


async def save_note(
    conn: AsyncConnection, user_id: str, body: NotebookIn, event_id: Any
) -> ReviewWrite:
    """Notebook saves never create a review card."""
    cur = await conn.execute(
        "insert into public.notebook_entries "
        "(id, user_id, kind, title, body, word_id, session_id, data) "
        "values (%s, %s, %s, %s, %s, (select id from public.words where id = %s), "
        "(select id from public.sessions where id = %s and user_id = %s), %s::jsonb) "
        "on conflict (id) do nothing returning 1",
        (
            body.id or event_id,
            user_id,
            body.kind,
            body.title.strip(),
            body.body,
            body.word_id,
            body.session_id,
            user_id,
            json.dumps(body.data, ensure_ascii=False),
        ),
    )
    return ReviewWrite("applied" if await cur.fetchone() else "duplicate")
