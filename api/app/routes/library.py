"""Lessons, readings, Notebook, Ink gallery, sentence analysis and the device outbox."""

from __future__ import annotations

import logging
from typing import Annotated, Any, Literal
from uuid import UUID

import ToJyutping
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from psycopg import AsyncConnection
from psycopg.errors import DataError
from pydantic import ValidationError

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_llm
from app.schemas import AnalyzeIn, NotebookIn, NotebookPatch, SentenceBreakdown, SyncEvent, SyncIn
from app.services import content
from app.services.ink import met_words, struggling_words
from app.services.keepsakes import settle
from app.services.prompts import mode_breakdown
from app.services.store import ensure_user, segment_with_status, settings_from_profile
from app.services.sync import apply_event, save_note
from app.services.words import UnknownWord

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.library")

_NOTE_COLUMNS = "id, kind, title, body, word_id, session_id, data, created_at, updated_at"


@router.post("/sync")
async def sync(
    body: SyncIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Apply outbox events in order and report each one.

    applied and duplicate are done. conflict means another device already answered that
    card, so this answer is dropped and the current card is returned. rejected events can
    never succeed. error means the client should keep the event and try again.
    """
    settings = settings_from_profile(await ensure_user(conn, user.id, user.email))
    results: list[dict[str, Any]] = []
    for raw in body.events:
        result: dict[str, Any] = {"event_id": str(raw.get("event_id"))}
        try:
            write = await apply_event(conn, user.id, SyncEvent.model_validate(raw), settings)
            result["status"] = "rejected" if write.status == "missing" else write.status
            if write.card is not None:
                result["card"] = {
                    key: write.card[key] for key in ("id", "version", "due", "state", "reps")
                }
        except ValidationError as e:
            result.update(status="rejected", detail=e.errors()[0]["msg"])
        except (UnknownWord, DataError) as e:
            result.update(status="rejected", detail=str(e))
        except Exception:  # noqa: BLE001 - one bad event must not block the outbox
            log.exception("sync event %s failed", result["event_id"])
            result["status"] = "error"
        results.append(result)
    if any(result["status"] == "applied" for result in results):
        try:
            # A word can lapse again before the learner opens the app, so note milestones now.
            await settle(conn, user.id, request.app.state.settings.laoshi_tz)
        except Exception:  # noqa: BLE001 - the answers are saved, and the next read settles again
            log.exception("keepsakes were not settled")
    return {"results": results}


@router.get("/lessons")
async def list_lessons(
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn)
) -> dict:
    cur = await conn.execute(
        "select lesson_id, status, step, step_id, completed_at from public.lesson_progress "
        "where user_id = %s",
        (user.id,),
    )
    progress = {}
    for row in await cur.fetchall():
        lesson = content.lessons().get(row["lesson_id"])
        if lesson:
            index = content.step_index(lesson, row["step"], row["step_id"])
            progress[lesson["id"]] = {
                "status": row["status"],
                "step": index,
                "step_id": lesson["steps"][index]["id"],
                "part": content.lesson_part(lesson, index),
                "completed_at": row["completed_at"],
            }
    return {
        "lessons": [
            {
                **{k: lesson[k] for k in ("id", "title", "title_zh", "summary", "minutes")},
                "steps": len(lesson["steps"]),
                "band": lesson.get("band", 1),
                "progress": progress.get(lesson["id"]),
            }
            for lesson in content.lessons().values()
        ]
    }


@router.get("/lessons/{lesson_id}")
async def read_lesson(
    lesson_id: str,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    lesson = content.lessons().get(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="lesson not found")
    return await content.full_item(conn, user.id, lesson)


@router.get("/readings")
async def list_readings(user: AuthUser = Depends(current_user)) -> dict:
    keys = ("id", "kind", "title", "title_en", "author", "era", "level")
    return {"readings": [{k: r[k] for k in keys} for r in content.readings().values()]}


@router.get("/readings/{reading_id}")
async def read_reading(
    reading_id: str,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    reading = content.readings().get(reading_id)
    if reading is None:
        raise HTTPException(status_code=404, detail="reading not found")
    return await content.full_item(conn, user.id, reading)


@router.get("/words/{word_id}/forms")
async def word_forms(
    word_id: int,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Traditional form and Cantonese reading, for side-by-side comparison."""
    cur = await conn.execute(
        "select hanzi, traditional, pinyin from public.words where id = %s", (word_id,)
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="word not found")
    readings = ToJyutping.get_jyutping_list(row["traditional"] or row["hanzi"])
    complete = all(reading for _, reading in readings)
    return {**row, "jyutping": " ".join(r for _, r in readings) if complete else None}


@router.post("/analyze")
async def analyze(
    body: AnalyzeIn,
    request: Request,
    explain: bool = False,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Split a sentence into words. ``explain`` adds a model-written breakdown."""
    tokens = await segment_with_status(conn, user.id, body.text)
    breakdown = None
    if explain:
        profile = await ensure_user(conn, user.id, user.email)
        breakdown = await require_llm(request).complete_json(
            [
                {"role": "system", "content": mode_breakdown()},
                {"role": "user", "content": body.text},
            ],
            SentenceBreakdown,
            temperature=0.2,
            max_tokens=800,
            model=settings_from_profile(profile)["llm_model"] or None,
        )
    return {"text": body.text, "tokens": tokens, "breakdown": breakdown}


@router.get("/notebook")
async def list_notes(
    kind: Literal["word", "sentence", "song", "reading", "note"] | None = None,
    q: Annotated[str, Query(max_length=100)] = "",
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    cur = await conn.execute(
        f"select {_NOTE_COLUMNS} from public.notebook_entries where user_id = %s "
        "and (%s::text is null or kind = %s) and (title ilike %s or body ilike %s) "
        "order by created_at desc limit 300",
        (user.id, kind, kind, f"%{q}%", f"%{q}%"),
    )
    return {"entries": await cur.fetchall()}


@router.post("/notebook", status_code=201)
async def add_note(
    body: NotebookIn,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    if body.id is None:
        raise HTTPException(status_code=422, detail="an entry needs an id")
    return {"status": (await save_note(conn, user.id, body, body.id)).status}


@router.patch("/notebook/{entry_id}")
async def edit_note(
    entry_id: UUID,
    body: NotebookPatch,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    cur = await conn.execute(
        "update public.notebook_entries set title = coalesce(%s, title), "
        "body = coalesce(%s, body), updated_at = now() "
        f"where id = %s and user_id = %s returning {_NOTE_COLUMNS}",
        (body.title, body.body, entry_id, user.id),
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="entry not found")
    return row


@router.delete("/notebook/{entry_id}", status_code=204)
async def delete_note(
    entry_id: UUID,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> None:
    await conn.execute(
        "delete from public.notebook_entries where id = %s and user_id = %s", (entry_id, user.id)
    )


@router.get("/ink")
async def list_ink(
    text: Annotated[str | None, Query(max_length=40)] = None,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """The personal gallery, newest first. ``text`` collects dated versions of one character."""
    cur = await conn.execute(
        "select id, mode, text, strokes, settings, created_at from public.ink_pieces "
        "where user_id = %s and (%s::text is null or text = %s) "
        "order by created_at desc limit 60",
        (user.id, text, text),
    )
    return {"pieces": await cur.fetchall()}


@router.get("/ink/words")
async def ink_words(
    limit: int = Query(default=60, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    return {
        "struggling": await struggling_words(conn, user.id),
        **await met_words(conn, user.id, limit, offset),
    }


@router.delete("/ink/{piece_id}", status_code=204)
async def delete_ink(
    piece_id: UUID,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> None:
    await conn.execute(
        "delete from public.ink_pieces where id = %s and user_id = %s", (piece_id, user.id)
    )
