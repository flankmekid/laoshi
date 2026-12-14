"""Adaptive placement test API and placement result handling."""

from __future__ import annotations

import json
import logging
import random
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import BAND_LABELS, PlacementAnswerIn
from app.services.placement import (
    PlacementState,
    apply_placement_words,
    build_placement_item,
    initial_state,
    new_word_start_band,
    record_answer,
)
from app.services.speech import SpeechError
from app.services.store import (
    ensure_user,
    get_active_character,
    settings_from_profile,
    update_profile_settings,
)
from app.services.tests_gen import (
    item_is_correct,
    make_meaning_item,
    make_reading_item,
    public_items,
)
from app.timeutil import utcnow

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.placement")


def _public(item: dict[str, Any]) -> dict[str, Any]:
    return public_items([item])[0]


def _label(band: int) -> str:
    return BAND_LABELS.get(band, str(band)) if band else "0"


async def _listening_available(request: Request) -> bool:
    speech = getattr(request.app.state, "speech", None)
    if speech is None or not speech.enabled:
        return False
    health = await speech.health()
    return health.get("tts") == "ok"


async def _next_item(
    conn: AsyncConnection,
    request: Request,
    *,
    band: int,
    asked: tuple[int, ...] | list[int],
    index: int,
    listening: bool,
    character: dict[str, Any],
    settings: dict[str, Any],
) -> dict[str, Any] | None:
    cur = await conn.execute(
        "select id, hanzi, pinyin, pinyin_numbered, meanings, hsk_band, example_zh, example_en "
        "from public.words where hsk_band = %s order by random() limit 160",
        (band,),
    )
    pool = list(await cur.fetchall())
    rng = random.Random()
    item = build_placement_item(index, pool, asked, rng, listening=listening)
    if item is None:
        return None
    if item["type"] != "listening":
        return item
    target = next((word for word in pool if word["id"] == item["word_id"]), None)
    speech = getattr(request.app.state, "speech", None)
    if target is None or speech is None:
        return make_reading_item(item["index"], target, pool, rng) if target else None
    try:
        name = await speech.tts(
            text=target["hanzi"],
            voice_id=character.get("voice_id"),
            provider=settings.get("tts_provider") or "local",
        )
    except SpeechError as e:
        log.warning("placement listening item fell back to reading: %s", e)
        replacement = make_reading_item(item["index"], target, pool, rng)
        if replacement is None:
            replacement = make_meaning_item(item["index"], target, pool, rng)
        return replacement
    item["audio_url"] = f"/api/audio/{name}"
    return item


async def _active_test(
    conn: AsyncConnection, user_id: str
) -> dict[str, Any] | None:
    cur = await conn.execute(
        "select id, state, current_item, result_band from public.placement_tests "
        "where user_id = %s and result_band is null order by created_at desc limit 1",
        (user_id,),
    )
    return await cur.fetchone()


@router.post("/placement/beginner")
async def start_as_beginner(
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await ensure_user(conn, user.id, user.email)
    await conn.execute(
        "update public.placement_tests set result_band = 0, current_item = null, "
        "updated_at = now() where user_id = %s and result_band is null",
        (user.id,),
    )
    await update_profile_settings(
        conn, user.id, {"placement_band": 0, "onboarding_step": "style"}
    )
    return {
        "result_band": 0,
        "label": "0",
        "starting_band": 1,
        "starting_label": _label(1),
    }


@router.post("/placement/start")
async def start_placement(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await get_active_character(conn, user.id)
    row = await _active_test(conn, user.id)

    if row is not None:
        state = PlacementState.from_dict(row["state"])
        if row.get("current_item") is not None:
            return {
                "test_id": str(row["id"]),
                "item": _public(row["current_item"]),
                "band": state.band,
                "answered": state.answered,
            }
        item = await _next_item(
            conn,
            request,
            band=state.band,
            asked=state.asked,
            index=state.answered,
            listening=state.listening,
            character=character,
            settings=settings,
        )
        if item is None:
            raise HTTPException(status_code=422, detail="this band has too few words for placement")
        await conn.execute(
            "update public.placement_tests set current_item = %s::jsonb, updated_at = now() "
            "where id = %s and user_id = %s",
            (_json(item), row["id"], user.id),
        )
        return {
            "test_id": str(row["id"]),
            "item": _public(item),
            "band": state.band,
            "answered": state.answered,
        }

    state = initial_state(listening=await _listening_available(request))
    item = await _next_item(
        conn,
        request,
        band=state.band,
        asked=state.asked,
        index=state.answered,
        listening=state.listening,
        character=character,
        settings=settings,
    )
    if item is None:
        raise HTTPException(status_code=422, detail="this band has too few words for placement")
    cur = await conn.execute(
        "insert into public.placement_tests (user_id, state, current_item) "
        "values (%s, %s::jsonb, %s::jsonb) returning id",
        (user.id, _json(state.as_dict()), _json(item)),
    )
    created = await cur.fetchone()
    return {
        "test_id": str(created["id"]),
        "item": _public(item),
        "band": state.band,
        "answered": state.answered,
    }


def _result_payload(result_band: int) -> dict[str, Any]:
    starting_band = new_word_start_band(result_band)
    return {
        "result_band": result_band,
        "label": _label(result_band),
        "starting_band": starting_band,
        "starting_label": _label(starting_band),
    }


async def _finish(
    conn: AsyncConnection,
    user_id: str,
    test_id: str,
    state: PlacementState,
) -> dict[str, Any]:
    result_band = state.highest_passed
    counts = await apply_placement_words(conn, user_id, result_band, utcnow())
    await update_profile_settings(
        conn, user_id, {"placement_band": result_band, "onboarding_step": "style"}
    )
    await conn.execute(
        "update public.placement_tests set state = %s::jsonb, current_item = null, "
        "result_band = %s, updated_at = now() where id = %s and user_id = %s",
        (_json(state.as_dict()), result_band, test_id, user_id),
    )
    return {**_result_payload(result_band), "words_added": counts}


@router.post("/placement/{test_id}/answer")
async def answer_placement(
    test_id: str,
    body: PlacementAnswerIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    cur = await conn.execute(
        "select id, state, current_item, result_band from public.placement_tests "
        "where id = %s and user_id = %s",
        (test_id, user.id),
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="placement test not found")
    if row["result_band"] is not None:
        raise HTTPException(status_code=409, detail="this placement test has finished")
    item = row.get("current_item")
    if item is None:
        raise HTTPException(status_code=409, detail="this placement test has no active item")

    correct = item_is_correct(item, body.answer)
    state = PlacementState.from_dict(row["state"])
    new_state, finished = record_answer(
        state, word_id=int(item["word_id"]), correct=correct
    )

    if not finished:
        profile = await ensure_user(conn, user.id, user.email)
        settings = settings_from_profile(profile)
        character = await get_active_character(conn, user.id)
        next_item = await _next_item(
            conn,
            request,
            band=new_state.band,
            asked=new_state.asked,
            index=new_state.answered,
            listening=new_state.listening,
            character=character,
            settings=settings,
        )
        if next_item is None:
            finished = True
        else:
            await conn.execute(
                "update public.placement_tests set state = %s::jsonb, current_item = %s::jsonb, "
                "updated_at = now() where id = %s and user_id = %s",
                (_json(new_state.as_dict()), _json(next_item), test_id, user.id),
            )
            return {
                "correct": correct,
                "finished": False,
                "item": _public(next_item),
                "band": new_state.band,
                "band_label": _label(new_state.band),
                "answered": new_state.answered,
            }

    if finished:
        payload = await _finish(conn, user.id, test_id, new_state)
        return {
            "correct": correct,
            "finished": True,
            "answered": new_state.answered,
            **payload,
        }
    raise AssertionError("unreachable")  # pragma: no cover


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)
