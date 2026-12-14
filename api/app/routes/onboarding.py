"""Onboarding helpers that need the LLM (the finish-screen greeting)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_llm
from app.schemas import BAND_LABELS, ChatReply, MAX_BAND
from app.services.codeswitch import target_ratio
from app.services.context import (
    build_prompt_context,
    normalize_style,
    prompt_materials,
)
from app.services.generation import complete_validated
from app.services.prompts import mode_onboarding_greeting
from app.services.speech import audio_url_or_none
from app.services.store import (
    ensure_user,
    get_active_character,
    settings_from_profile,
)
from app.timeutil import utcnow

router = APIRouter(prefix="/api")


@router.post("/onboarding/greeting")
async def onboarding_greeting(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    llm = require_llm(request)
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await get_active_character(conn, user.id)
    name = (
        (profile.get("display_name") or "").strip()
        or (user.email or "").split("@")[0].strip()
        or "friend"
    )
    placement = int(settings.get("placement_band") or 0)
    level = max(1, min(MAX_BAND, placement))
    now = utcnow()
    context = await build_prompt_context(
        conn,
        user.id,
        character=character,
        settings=settings,
        topic="first lesson introduction",
        now=now,
        tz=request.app.state.settings.laoshi_tz,
    )
    style = normalize_style(character)
    coverage = next(
        (band.coverage for band in context.estimate.bands if band.band == level), 0.0
    )
    ratio = target_ratio(
        level,
        float(style.get("switch_speed", 0.5)),
        level_coverage=coverage,
        speak_only_chinese=context.estimate.only_chinese,
    )
    context.document["level"] = level
    context.document["ratio"] = ratio
    context.ratio = ratio
    memories, mistakes = await prompt_materials(
        conn, user.id, request.app.state.embedder, "first lesson introduction"
    )
    system = context.system_prompt(
        character=character,
        memories=memories,
        mistakes=mistakes,
        mode=mode_onboarding_greeting(
            name=name[:32], band_label=BAND_LABELS.get(level, str(level))
        ),
    )
    try:
        value, tokens, result = await complete_validated(
            llm=llm,
            conn=conn,
            user_id=user.id,
            context=context,
            schema=ChatReply,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": "Greet the student now."},
            ],
            get_text=lambda reply: reply.reply,
            temperature=0.7,
            max_tokens=450,
            model=settings.get("llm_model") or None,
        )
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=502, detail="laoshi could not say hello") from e
    speech = getattr(request.app.state, "speech", None)
    audio_url = (
        await audio_url_or_none(speech, text=value.reply, character=character, settings=settings)
        if speech is not None
        else None
    )
    return {
        "reply": value.reply,
        "translation": value.translation,
        "expression": value.expression,
        "tokens": tokens,
        "audio_url": audio_url,
        "level": level,
        "label": BAND_LABELS.get(level, str(level)),
        "validation": {
            "passed": result.passed,
            "ratio": result.ratio,
            "unknown_count": result.unknown_count,
            "allowance": result.allowance,
        },
    }
