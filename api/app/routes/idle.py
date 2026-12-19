import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.services.idle import IdleError, serve_line
from app.services.progress import compute_user_estimate
from app.services.speech import audio_url_or_none
from app.services.store import ensure_user, get_active_character, settings_from_profile
from app.services.translations import resolve_translation_mode

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.idle")


@router.get("/idle-lines/next")
async def idle_next(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await get_active_character(conn, user.id)
    estimate = await compute_user_estimate(conn, user.id)
    band = max(1, min(7, estimate.level))
    try:
        line = await serve_line(request, conn, user.id, band, character, settings)
    except IdleError as e:
        message = str(e)
        status = 503 if "not configured" in message else 502
        raise HTTPException(status_code=status, detail=message) from e
    speech = getattr(request.app.state, "speech", None)
    audio_url = (
        await audio_url_or_none(
            speech, text=line["text"], character=character, settings=settings, owner=user.id
        )
        if speech is not None
        else None
    )
    line["audio_url"] = audio_url
    return {
        "line": line,
        "band_label": "7-9" if band == 7 else str(band),
        "translation_mode": resolve_translation_mode(
            settings.get("translations"), estimate.level
        ),
    }
