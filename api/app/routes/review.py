import random
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import ReviewAnswerIn, SuggestionDecision
from app.services.exercises import build_exercise, similar_words
from app.services.learning import save_review
from app.services.review_queue import (
    RETURN_AFTER_DAYS,
    build_queue,
    diagnostic_cards,
    interleave,
)
from app.services.rewards import counters
from app.services.store import ensure_user, settings_from_profile
from app.services.suggestions import daily_suggestions, decide
from app.timeutil import study_day, study_day_start, utcnow

router = APIRouter(prefix="/api")
CARD_FIELDS = (
    "version", "state", "stability", "difficulty", "due", "reps", "lapses", "last_rating", "known",
)


@router.get("/review/queue")
async def review_queue(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
    minutes: Annotated[int | None, Query(ge=1, le=120)] = None,
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    now = utcnow()
    tz = request.app.state.settings.laoshi_tz
    queue = await build_queue(conn, user.id, settings, now, tz, minutes=minutes)
    words = [item["word"] for item in queue.skills if item["word"]]
    if words:
        others = await similar_words(conn, words)
        for item in queue.skills:
            if item["word"] and item["skill"] != "handwriting":
                item["exercise"] = build_exercise(
                    item["skill"], item["word"], others, random.Random()
                )
    next_due = queue.learning_later_next_due
    next_in_seconds = (
        max(0, round((next_due - now).total_seconds())) if next_due is not None else None
    )
    return {
        "due": queue.due,
        "new": queue.new,
        "items": interleave([*queue.due, *queue.new], queue.skills),
        "counts": {
            "due_total": queue.due_total,
            "due_returned": len(queue.due),
            "skills_due": len(queue.skills),
            "postponed": queue.postponed,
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
        "days_away": queue.days_away,
        "offer_diagnostic": queue.days_away >= RETURN_AFTER_DAYS,
        "server_time": now,
    }


@router.get("/review/diagnostic")
async def review_diagnostic(
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """An optional sample of studied words after a long break."""
    profile = await ensure_user(conn, user.id, user.email)
    cards = await diagnostic_cards(conn, user.id, settings_from_profile(profile), utcnow())
    return {"items": cards}


@router.post("/review/answer")
async def review_answer(
    body: ReviewAnswerIn,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)

    write = await save_review(
        conn,
        user.id,
        user_word_id=body.user_word_id,
        rating=body.rating,
        settings=settings,
        version=body.version,
        event_id=body.event_id,
        occurred_at=body.occurred_at,
        duration_ms=body.duration_ms,
    )
    if write.status == "missing":
        raise HTTPException(status_code=404, detail="card not found")
    card = write.card

    return {
        "status": write.status,
        "user_word_id": body.user_word_id,
        "rating": body.rating,
        **{key: card[key] for key in CARD_FIELDS},
        "elapsed_days": write.elapsed_days,
        "scheduled_days": write.scheduled_days,
        "server_time": utcnow(),
    }


@router.get("/review/summary")
async def review_summary(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """What happened today, shown after the cards."""
    tz = request.app.state.settings.laoshi_tz
    start = study_day_start(utcnow(), tz)
    today = await counters(conn, user.id, tz, start)
    cur = await conn.execute(
        "select rating, count(*) as n from public.review_logs "
        "where user_id = %s and reviewed_at >= %s group by rating",
        (user.id, start),
    )
    ratings = {str(row["rating"]): row["n"] for row in await cur.fetchall()}
    cur = await conn.execute(
        "select w.id, w.hanzi, w.pinyin, w.meanings, count(*) as misses "
        "from public.review_logs r join public.user_words uw on uw.id = r.user_word_id "
        "join public.words w on w.id = uw.word_id "
        "where r.user_id = %s and r.reviewed_at >= %s and r.rating = 1 "
        "group by w.id order by misses desc, w.id limit 6",
        (user.id, start),
    )
    return {**today, "ratings": ratings, "hardest": await cur.fetchall()}


@router.get("/suggestions")
async def suggestions(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Today's words from chat, waiting for a decision."""
    profile = await ensure_user(conn, user.id, user.email)
    limit = settings_from_profile(profile)["chat_words_per_day"]
    day = study_day(utcnow(), request.app.state.settings.laoshi_tz)
    return {"limit": limit, "items": await daily_suggestions(conn, user.id, day, limit)}


@router.post("/suggestions/{suggestion_id}")
async def decide_suggestion(
    suggestion_id: int,
    body: SuggestionDecision,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    status = await decide(conn, user.id, suggestion_id, body.action)
    if status is None:
        raise HTTPException(status_code=404, detail="suggestion not found")
    return {"status": status}
