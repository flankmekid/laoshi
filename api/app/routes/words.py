from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import DeckAddIn
from app.services.serializers import word_with_state
from app.services.store import ensure_user
from app.services.tokenize import plain_pinyin
from app.services.words import UnknownWord, add_words
from app.timeutil import study_day_start, utcnow

router = APIRouter(prefix="/api")

_WORD_COLUMNS = (
    "w.id, w.hanzi, w.traditional, w.pinyin, w.pinyin_numbered, w.meanings, w.hsk_band, "
    "w.frequency_rank, w.source, w.pos, w.example_zh, w.example_pinyin, w.example_en"
)


@router.get("/words")
async def list_words(
    request: Request,
    known: bool = False,
    today: bool = False,
    band: int | None = Query(default=None, ge=1, le=7),
    q: str | None = Query(default=None, max_length=60),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    where: list[str] = []
    params: list[Any] = []
    if known:
        where.append(
            "exists (select 1 from public.user_words k "
            "where k.user_id = %s and k.word_id = w.id and k.known)"
        )
        params.append(user.id)
    if today:
        where.append(
            "exists (select 1 from public.skill_events e "
            "where e.user_id = %s and e.word_id = w.id and e.occurred_at >= %s "
            "and e.result in ('success', 'partial', 'fail') "
            "and e.assistance not in ('trace', 'lookup') "
            "and (e.skill <> 'handwriting' or e.character = w.hanzi))"
        )
        params.extend([user.id, study_day_start(utcnow(), request.app.state.settings.laoshi_tz)])
    if band is not None:
        where.append("w.hsk_band = %s")
        params.append(band)
    query = (q or "").strip()
    if query:
        pattern = f"%{query}%"
        conditions = [
            "w.hanzi ilike %s",
            "w.traditional ilike %s",
            "w.pinyin ilike %s",
            "w.meanings::text ilike %s",
        ]
        query_params: list[Any] = [pattern, pattern, pattern, pattern]
        plain = plain_pinyin(query)
        if plain:
            conditions.append("w.pinyin_plain ilike %s")
            query_params.append(f"%{plain}%")
        where.append("(" + " or ".join(conditions) + ")")
        params.extend(query_params)

    where_sql = (" where " + " and ".join(where)) if where else ""
    count_cur = await conn.execute(
        f"select count(*) as total from public.words w{where_sql}", params
    )
    total = (await count_cur.fetchone())["total"]

    order_parts = []
    order_params: list[Any] = []
    if query:
        order_parts.append("(w.hanzi = %s) desc")
        order_params.append(query)
    order_parts.extend(
        [
            "(w.hsk_band is null)",
            "w.hsk_band nulls last",
            "w.frequency_rank nulls last",
            "w.id",
        ]
    )
    sql = (
        f"select {_WORD_COLUMNS}, uw.id as user_word_id, uw.known, uw.state, uw.due, "
        "uw.reps, uw.lapses, uw.last_rating, uw.added_from "
        "from public.words w "
        "left join public.user_words uw on uw.word_id = w.id and uw.user_id = %s"
        f"{where_sql} order by {', '.join(order_parts)} limit %s offset %s"
    )
    cur = await conn.execute(sql, [user.id, *params, *order_params, limit, offset])
    rows = await cur.fetchall()
    return {
        "items": [word_with_state(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/words/{word_id}")
async def get_word(
    word_id: int,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    cur = await conn.execute(
        f"select {_WORD_COLUMNS}, uw.id as user_word_id, uw.known, uw.state, uw.due, "
        "uw.reps, uw.lapses, uw.last_rating, uw.added_from "
        "from public.words w "
        "left join public.user_words uw on uw.word_id = w.id and uw.user_id = %s "
        "where w.id = %s",
        (user.id, word_id),
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="word not found")
    return word_with_state(row)


@router.post("/words/deck")
async def add_to_deck(
    body: DeckAddIn,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await ensure_user(conn, user.id, user.email)
    try:
        results = await add_words(conn, user.id, body.items, body.added_from)
    except UnknownWord as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"added": sum(1 for r in results if r["added"]), "items": results}
