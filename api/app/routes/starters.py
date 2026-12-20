"""An opening is saved only when the learner selects it."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from psycopg import AsyncConnection
from pydantic import BaseModel, Field

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_llm
from app.services.scenarios import scenario_level
from app.services.sessions import create_session, insert_message
from app.services.starters import AUTHORED, CATALOG, TOPICS, cached, interests, suggestions
from app.services.store import get_active_character, segment_with_status

router = APIRouter(prefix="/api/starters")


class Options(BaseModel):
    hidden: list[str] = Field(default_factory=list, max_length=24)
    recent: list[str] = Field(default_factory=list, max_length=12)
    refresh: bool = False


class Opening(BaseModel):
    id: str = Field(max_length=64)


@router.get("/catalog")
async def catalog(user: AuthUser = Depends(current_user)) -> dict:
    return {"topics": CATALOG}


@router.post("/suggest")
async def suggest(
    body: Options, request: Request, response: Response,
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    level = await scenario_level(conn, user.id)
    items = await suggestions(
        conn, user.id, request.app.state.llm, level, body.hidden, body.recent, body.refresh
    )
    return {"items": items}


@router.post("/open", status_code=201)
async def open_starter(
    body: Opening, request: Request,
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn),
) -> dict:
    require_llm(request)
    item = AUTHORED.get(body.id)
    if not item:
        revision = (await scenario_level(conn, user.id), (await interests(conn, user.id))[0])
        item = next((q for q in cached(user.id, revision) if q["id"] == body.id), None)
    if not item:
        raise HTTPException(409, "That question expired. Try another one.")
    if not (await request.app.state.meter.today(user.id))["available"]:
        raise HTTPException(429, "Live chat has reached today's limit.")
    topic = TOPICS[item["subject"]]
    character = await get_active_character(conn, user.id)
    tokens = await segment_with_status(conn, user.id, item["zh"])
    async with conn.transaction():
        session = await create_session(
            conn, user.id, "chat", topic["label"], str(character["id"]),
            meta={"starter_subject": item["subject"], "starter_id": item["id"]},
        )
        await insert_message(
            conn, user.id, str(session["id"]), "assistant", item["zh"],
            tokens=tokens, translation=item["en"], expression="happy", extra={"type": "chat_reply"},
        )
    return {"id": str(session["id"])}
