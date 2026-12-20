import json
import logging
import random

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import BAND_LABELS, TestCreateIn, TestSubmitIn
from app.services.keepsakes import settle
from app.services.speech import SpeechError
from app.services.store import ensure_user, get_active_character, settings_from_profile
from app.services.tests_gen import (
    build_band_test,
    grade_test,
    make_meaning_item,
    make_reading_item,
    public_items,
)

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.tests")


@router.post("/tests", status_code=201)
async def create_test(
    body: TestCreateIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await get_active_character(conn, user.id)

    cur = await conn.execute(
        "select id, hanzi, pinyin, pinyin_numbered, meanings, hsk_band, example_zh, example_en "
        "from public.words where hsk_band = %s order by random() limit 160",
        (body.band,),
    )
    pool = list(await cur.fetchall())
    if len(pool) < 24:
        raise HTTPException(status_code=422, detail="this band has too few words for a test")

    speech = getattr(request.app.state, "speech", None)
    listening = False
    if speech is not None and speech.enabled:
        health = await speech.health()
        listening = health.get("tts") == "ok"

    rng = random.Random()
    try:
        items = build_band_test(pool, rng=rng, listening=listening)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    if listening:
        by_id = {w["id"]: w for w in pool}
        for position, item in enumerate(items):
            if item["type"] != "listening":
                continue
            target = by_id.get(item.get("word_id"))
            if target is None:
                items[position] = _fallback_item(item, pool, rng, by_id)
                continue
            try:
                name = await speech.tts(
                    text=target["hanzi"],
                    voice_id=character.get("voice_id"),
                    provider=settings.get("tts_provider") or "local",
                )
                item["audio_url"] = f"/api/audio/{name}"
            except SpeechError as e:
                log.warning("listening item fell back to reading: %s", e)
                items[position] = _fallback_item(item, pool, rng, by_id)

    cur = await conn.execute(
        "insert into public.tests (user_id, hsk_band, kind, items) values (%s, %s, %s, %s::jsonb) "
        "returning id, created_at",
        (user.id, body.band, body.kind, _json(items)),
    )
    created = await cur.fetchone()
    return {
        "id": str(created["id"]),
        "band": body.band,
        "label": BAND_LABELS.get(body.band, str(body.band)),
        "kind": body.kind,
        "created_at": created["created_at"],
        "items": public_items(items),
    }


def _fallback_item(item, pool, rng, by_id):
    target = by_id.get(item.get("word_id"))
    if target is not None:
        replacement = make_reading_item(item["index"], target, pool, rng)
        if replacement is not None:
            return replacement
        replacement = make_meaning_item(item["index"], target, pool, rng)
        if replacement is not None:
            return replacement
    return {
        "index": item["index"],
        "type": "meaning",
        "prompt": "Question unavailable",
        "choices": ["A", "B", "C", "D"],
        "answer_index": 0,
    }


@router.post("/tests/{test_id}/submit")
async def submit_test(
    test_id: str,
    body: TestSubmitIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    cur = await conn.execute(
        "select id, hsk_band, kind, items from public.tests where id = %s and user_id = %s",
        (test_id, user.id),
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="test not found")
    items = row["items"] or []
    if len(body.answers) != len(items):
        raise HTTPException(
            status_code=422,
            detail=f"expected {len(items)} answers, got {len(body.answers)}",
        )

    result = grade_test(items, body.answers)
    cur = await conn.execute(
        "insert into public.test_results (user_id, test_id, score, passed, item_results) "
        "values (%s, %s, %s, %s, %s::jsonb) returning id, created_at",
        (user.id, test_id, result["score"], result["passed"], _json(result["items"])),
    )
    saved = await cur.fetchone()
    if result["passed"]:
        await settle(conn, user.id, request.app.state.settings.laoshi_tz)
    return {
        "test_id": test_id,
        "result_id": saved["id"],
        "band": row["hsk_band"],
        "score": result["score"],
        "passed": result["passed"],
        "correct": result["correct"],
        "total": result["total"],
        "created_at": saved["created_at"],
        "items": result["items"],
    }


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False)
