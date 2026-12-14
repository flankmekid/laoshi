import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import DeckAddIn
from app.services.serializers import word_with_state
from app.services.store import ensure_user
from app.services.tokenize import pinyin_for, plain_pinyin

router = APIRouter(prefix="/api")

_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

_WORD_COLUMNS = (
    "w.id, w.hanzi, w.traditional, w.pinyin, w.pinyin_numbered, w.meanings, w.hsk_band, "
    "w.frequency_rank, w.source, w.pos, w.example_zh, w.example_pinyin, w.example_en"
)


@router.get("/words")
async def list_words(
    band: int | None = Query(default=None, ge=1, le=7),
    q: str | None = Query(default=None, max_length=60),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    where: list[str] = []
    params: list[Any] = []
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


async def _resolve_word_id(conn: AsyncConnection, item) -> tuple[int, str]:
    if item.word_id is not None:
        row = await conn.execute(
            "select id, hanzi from public.words where id = %s", (item.word_id,)
        )
        found = await row.fetchone()
        if found is None:
            raise HTTPException(status_code=404, detail=f"word {item.word_id} not found")
        return found["id"], found["hanzi"]

    hanzi = (item.hanzi or "").strip()
    if not hanzi or not _CJK.search(hanzi):
        raise HTTPException(status_code=422, detail="hanzi is required for a new deck item")
    existing = await conn.execute(
        "select id, hanzi from public.words where hanzi = %s "
        "order by (hsk_band is null), hsk_band nulls last, id limit 1",
        (hanzi,),
    )
    found = await existing.fetchone()
    if found:
        return found["id"], found["hanzi"]

    pinyin = (item.pinyin or "").strip() or pinyin_for(hanzi)
    meanings = [str(m).strip() for m in (item.meanings or []) if str(m).strip()][:6]
    inserted = await conn.execute(
        "insert into public.words (hanzi, pinyin, pinyin_plain, meanings, source) "
        "values (%s, %s, %s, %s::jsonb, 'user') "
        "on conflict (hanzi, pinyin) do nothing returning id",
        (hanzi, pinyin, plain_pinyin(pinyin), _json(meanings)),
    )
    row = await inserted.fetchone()
    if row is None:
        again = await conn.execute(
            "select id from public.words where hanzi = %s and pinyin = %s", (hanzi, pinyin)
        )
        row = await again.fetchone()
    if row is None:  # pragma: no cover
        raise HTTPException(status_code=500, detail="could not create the word")
    return row["id"], hanzi


@router.post("/words/deck")
async def add_to_deck(
    body: DeckAddIn,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await ensure_user(conn, user.id, user.email)
    results = []
    async with conn.transaction():
        for item in body.items:
            word_id, hanzi = await _resolve_word_id(conn, item)
            cur = await conn.execute(
                "insert into public.user_words (user_id, word_id, added_from) "
                "values (%s, %s, %s) on conflict (user_id, word_id) do nothing returning id",
                (user.id, word_id, body.added_from),
            )
            added = await cur.fetchone() is not None
            results.append({"word_id": word_id, "hanzi": hanzi, "added": added})
    return {"added": sum(1 for r in results if r["added"]), "items": results}


def _json(value) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)
