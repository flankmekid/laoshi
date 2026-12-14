import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import Reaction, ReviewAnswerIn
from app.services.context import build_prompt_context, prompt_materials
from app.services.generation import complete_validated
from app.services.prompts import mode_review_reaction
from app.services.review_queue import build_queue
from app.services.sessions import get_session, insert_message
from app.services.speech import audio_url_or_none
from app.services.srs import apply_review
from app.services.store import ensure_user, get_active_character, settings_from_profile
from app.timeutil import utcnow

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.review")


@router.get("/review/queue")
async def review_queue(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    now = utcnow()
    tz = request.app.state.settings.laoshi_tz
    queue = await build_queue(
        conn, user.id, settings, now, tz
    )
    next_due = queue.learning_later_next_due
    next_in_seconds = (
        max(0, round((next_due - now).total_seconds())) if next_due is not None else None
    )
    return {
        "due": queue.due,
        "new": queue.new,
        "counts": {
            "due_total": queue.due_total,
            "due_returned": len(queue.due),
            "new_on_deck": queue.new_on_deck,
            "new_returned": len(queue.new),
            "remaining_new": queue.remaining_new,
            "new_per_day": queue.new_per_day,
        },
        "learning_later": {
            "count": queue.learning_later_count,
            "next_due": next_due,
            "next_in_seconds": next_in_seconds,
        },
        "server_time": now,
    }


@router.post("/review/answer")
async def review_answer(
    body: ReviewAnswerIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    now = utcnow()

    session = None
    if body.session_id is not None:
        session = await get_session(conn, user.id, str(body.session_id))
        if session is None:
            raise HTTPException(status_code=404, detail="session not found")
        if session["kind"] != "review":
            raise HTTPException(status_code=409, detail="this is not a review session")
        if session["ended_at"] is not None:
            raise HTTPException(status_code=409, detail="this session has ended")

    cur = await conn.execute(
        "select uw.id, uw.state, uw.step, uw.stability, uw.difficulty, uw.due, "
        "uw.last_review, uw.reps, uw.lapses, uw.last_rating, uw.known, "
        "w.id as word_id, w.hanzi, w.traditional, w.pinyin, w.pinyin_numbered, "
        "w.meanings, w.hsk_band, w.frequency_rank, w.source, w.pos, "
        "w.example_zh, w.example_pinyin, w.example_en "
        "from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.id = %s and uw.user_id = %s",
        (body.user_word_id, user.id),
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="card not found")

    outcome = apply_review(
        row, body.rating, now, duration_ms=body.duration_ms, settings=settings
    )
    async with conn.transaction():
        updated = await conn.execute(
            "update public.user_words set state = %s, step = %s, stability = %s, "
            "difficulty = %s, due = %s, last_review = %s, reps = %s, lapses = %s, "
            "last_rating = %s where id = %s and user_id = %s",
            (
                outcome.state,
                outcome.step,
                outcome.stability,
                outcome.difficulty,
                outcome.due,
                outcome.last_review,
                outcome.reps,
                outcome.lapses,
                outcome.last_rating,
                body.user_word_id,
                user.id,
            ),
        )
        if updated.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="the card changed before it could be saved; reload and try again",
            )
        inserted = await conn.execute(
            "insert into public.review_logs "
            "(user_id, user_word_id, rating, reviewed_at, elapsed_days, scheduled_days, duration_ms) "
            "values (%s, %s, %s, %s, %s, %s, %s)",
            (
                user.id,
                body.user_word_id,
                body.rating,
                now,
                outcome.elapsed_days,
                outcome.scheduled_days,
                body.duration_ms,
            ),
        )
        if inserted.rowcount != 1:
            raise HTTPException(status_code=500, detail="the review log could not be saved")

    cur = await conn.execute(
        "select known from public.user_words where id = %s and user_id = %s",
        (body.user_word_id, user.id),
    )
    fresh = await cur.fetchone()

    reaction = None
    if session is not None:
        try:
            character = await get_active_character(
                conn,
                user.id,
                str((session.get("meta") or {}).get("character_id") or "") or None,
            )
            reaction = await _reaction(
                request, conn, user.id, row, body.rating, character, settings, str(session["id"])
            )
        except Exception:  # noqa: BLE001 - the grade must not fail because a reaction failed
            log.exception("review reaction failed")

    return {
        "user_word_id": body.user_word_id,
        "rating": body.rating,
        "state": outcome.state,
        "stability": outcome.stability,
        "difficulty": outcome.difficulty,
        "due": outcome.due,
        "reps": outcome.reps,
        "lapses": outcome.lapses,
        "last_rating": outcome.last_rating,
        "known": bool(fresh["known"]) if fresh else False,
        "elapsed_days": outcome.elapsed_days,
        "scheduled_days": outcome.scheduled_days,
        "reaction": reaction,
        "server_time": now,
    }


async def _reaction(
    request: Request,
    conn: AsyncConnection,
    user_id: str,
    row: dict[str, Any],
    rating: int,
    character: dict[str, Any],
    settings: dict[str, Any],
    session_id: str,
) -> dict[str, Any] | None:
    llm = getattr(request.app.state, "llm", None)
    if llm is None:
        return None
    word = {
        "id": row["word_id"],
        "hanzi": row["hanzi"],
        "pinyin": row["pinyin"],
        "meanings": row.get("meanings") or [],
        "hsk_band": row.get("hsk_band"),
    }
    now = utcnow()
    context = await build_prompt_context(
        conn,
        user_id,
        character=character,
        settings=settings,
        topic=word["hanzi"],
        now=now,
        tz=request.app.state.settings.laoshi_tz,
        extra_targets=[word],
    )
    memories, mistakes = await prompt_materials(
        conn,
        user_id,
        request.app.state.embedder,
        f"{word['hanzi']} {word['pinyin']} {' '.join(word['meanings'])}",
    )
    system = context.system_prompt(
        character=character,
        memories=memories,
        mistakes=mistakes,
        mode=mode_review_reaction(word=word, rating=rating),
    )
    value, tokens, result = await complete_validated(
        llm=llm,
        conn=conn,
        user_id=user_id,
        context=context,
        schema=Reaction,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": "Recorded. React now."},
        ],
        get_text=lambda v: v.text,
        temperature=0.6,
        max_tokens=250,
        model=settings.get("llm_model") or None,
    )
    speech = getattr(request.app.state, "speech", None)
    audio_url = (
        await audio_url_or_none(speech, text=value.text, character=character, settings=settings)
        if speech is not None
        else None
    )
    message = await insert_message(
        conn,
        user_id,
        session_id,
        "assistant",
        value.text,
        tokens=tokens,
        audio_url=audio_url,
        expression=value.expression,
        extra={
            "type": "review_reaction",
            "user_word_id": row["id"],
            "word_id": row["word_id"],
            "word_hanzi": row["hanzi"],
            "rating": rating,
            "validation": {
                "passed": result.passed,
                "ratio": result.ratio,
                "unknown_count": result.unknown_count,
                "allowance": result.allowance,
            },
        },
    )
    return {
        "id": message["id"],
        "role": "assistant",
        "text": message["text"],
        "expression": message["expression"],
        "tokens": message["tokens"],
        "audio_url": message["audio_url"],
        "created_at": message["created_at"],
    }
