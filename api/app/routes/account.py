"""Memories, progress, rewards and spending for the signed-in account."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import MemoryPatch
from app.services.keepsakes import list_keepsakes, open_keepsakes, read_letter
from app.services.memories import forget_all, forget_memory, list_memories, update_memory
from app.services.rewards import (
    PurchaseError,
    catalog,
    claim_achievements,
    monthly_report,
    progress,
    purchase,
    totals,
    unlocked,
)
from app.services.store import ensure_user, settings_from_profile
from app.services.study import study_bands, warmup

router = APIRouter(prefix="/api")


@router.get("/memories")
async def memories(
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn)
) -> dict:
    return {"memories": await list_memories(conn, user.id)}


@router.patch("/memories/{memory_id}")
async def edit_memory(
    memory_id: int,
    body: MemoryPatch,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    found = await update_memory(
        conn,
        request.app.state.embedder,
        user.id,
        memory_id,
        content=body.content.strip() if body.content else None,
        approve=body.approve,
    )
    if not found:
        raise HTTPException(status_code=404, detail="memory not found")
    return {"saved": True}


@router.delete("/memories/{memory_id}", status_code=204)
async def remove_memory(
    memory_id: int,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> None:
    if not await forget_memory(conn, user.id, memory_id):
        raise HTTPException(status_code=404, detail="memory not found")


@router.delete("/memories")
async def remove_all_memories(
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn)
) -> dict:
    return {"deleted": await forget_all(conn, user.id)}


@router.get("/progress")
async def read_progress(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    return await progress(conn, user.id, request.app.state.settings.laoshi_tz)


@router.post("/achievements/{target}/claim")
async def claim(
    target: str,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    try:
        return await claim_achievements(conn, user.id, request.app.state.settings.laoshi_tz, target)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown achievement") from exc


@router.get("/study")
async def read_study(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    return await study_bands(conn, user.id, request.app.state.settings.laoshi_tz)


@router.get("/warmup")
async def read_warmup(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    settings = settings_from_profile(await ensure_user(conn, user.id, user.email))
    tz = request.app.state.settings.laoshi_tz
    return {"exercises": await warmup(conn, user.id, tz, voice=settings["voice_enabled"])}


@router.get("/keepsakes")
async def keepsakes(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    return {"items": await list_keepsakes(conn, user.id, request.app.state.settings.laoshi_tz)}


@router.post("/keepsakes/{target}/open")
async def open_keepsake(
    target: str,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    return await open_keepsakes(conn, user.id, target)


@router.get("/letters/{band}")
async def letter(
    band: Annotated[int, Path(ge=1, le=7)],
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    found = await read_letter(conn, user.id, band)
    if found is None:
        raise HTTPException(status_code=404, detail="Pass this band test to receive its letter")
    return found


@router.get("/progress/{year}/{month}")
async def read_month(
    year: Annotated[int, Path(ge=2020, le=2100)],
    month: Annotated[int, Path(ge=1, le=12)],
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    return await monthly_report(conn, user.id, request.app.state.settings.laoshi_tz, year, month)


@router.get("/shop")
async def shop(
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    settings = request.app.state.settings
    owned = await unlocked(conn, user.id)
    return {
        "coins": (await totals(conn, user.id))["coins"],
        "preview": settings.cosmetics_preview,
        "items": [
            {"id": item_id, **item, "owned": item_id in owned}
            for item_id, item in catalog(settings.moonlight_price).items()
        ],
    }


@router.post("/shop/{item_id}")
async def buy(
    item_id: str,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    try:
        return await purchase(conn, user.id, item_id, request.app.state.settings.moonlight_price)
    except PurchaseError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.get("/usage")
async def usage(request: Request, user: AuthUser = Depends(current_user)) -> dict:
    """Today's AI spending and whether the AI features can run."""
    state = request.app.state
    return {
        **await state.meter.today(user.id),
        "llm": state.llm is not None,
        "search": state.search is not None,
    }
