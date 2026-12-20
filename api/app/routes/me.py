from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection
from pydantic import ValidationError

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import ProfilePatch, UserSettings
from app.services.keepsakes import keepsake_ids
from app.services.progress import compute_user_estimate, estimate_payload
from app.services.rewards import catalog, cosmetics_in, unlocked
from app.services.serializers import character_out
from app.services.store import (
    ensure_user,
    get_active_character,
    get_profile,
    settings_from_profile,
)
from app.services.translations import resolve_translation_mode

router = APIRouter(prefix="/api")


def user_payload(user: AuthUser, profile: dict) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": profile.get("display_name"),
        "avatar_url": profile.get("avatar_url"),
    }


@router.get("/me")
async def me(
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    character = await get_active_character(conn, user.id)
    estimate = await compute_user_estimate(conn, user.id)
    settings = settings_from_profile(profile)
    return {
        "user": user_payload(user, profile),
        "settings": settings,
        "character": character_out(character),
        "estimate": estimate_payload(estimate),
        "keepsakes": await keepsake_ids(conn, user.id),
        "translation_mode": resolve_translation_mode(
            settings.get("translations"), estimate.level
        ),
    }


@router.patch("/me")
async def patch_me(
    body: ProfilePatch,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    fields = body.model_fields_set
    updates: list[str] = []
    params: list = []
    if "display_name" in fields:
        updates.append("display_name = %s")
        params.append(body.display_name)
    if "avatar_url" in fields:
        updates.append("avatar_url = %s")
        params.append(body.avatar_url)
    if body.settings is not None:
        current = settings_from_profile(profile)
        merged = {**current, **body.settings}
        try:
            validated = UserSettings(**merged).model_dump()
        except ValidationError as e:
            raise HTTPException(status_code=422, detail=e.errors()) from e
        config = request.app.state.settings
        added = cosmetics_in(validated) - cosmetics_in(current)
        if added and not config.cosmetics_preview:
            locked = added.difference(await unlocked(conn, user.id))
            if locked:
                title = catalog(config.moonlight_price)[min(locked)]["title"]
                raise HTTPException(status_code=409, detail=f"{title} is not unlocked yet")
        updates.append("settings = %s::jsonb")
        params.append(_dumps(validated))
    if updates:
        params.append(user.id)
        await conn.execute(
            "update public.profiles set " + ", ".join(updates) + " where user_id = %s",
            params,
        )
    fresh = await get_profile(conn, user.id)
    return {
        "user": user_payload(user, fresh),
        "settings": settings_from_profile(fresh),
    }


def _dumps(value) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)
