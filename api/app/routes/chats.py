"""Conversations: separate threads, streamed turns, roleplay, images and forgetting."""

from __future__ import annotations

import json
import logging
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response, StreamingResponse
from psycopg import AsyncConnection
from starlette.concurrency import run_in_threadpool

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_llm
from app.schemas import ChatStartIn, RoleplayIn, SessionPatch, TurnIn
from app.services.boundaries import boundary
from app.services.chat import FAILURES, TurnBusy, get_turn, open_turn, release_expired, with_images
from app.services.chat_titles import user_title
from app.services.content import lesson_scene
from app.services.friendship import STORIES, friendship
from app.services.images import ImageError, prepare_image
from app.services.memories import delete_chat
from app.services.scenarios import (
    build_custom_scenario,
    choose_scenario,
    resolve_category,
    scenario_level,
    scenario_public,
)
from app.services.sessions import (
    MESSAGE_COLUMNS,
    create_session,
    insert_message,
    message_public,
    require_session,
    session_public,
)
from app.services.speech import audio_url
from app.services.store import ensure_user, get_active_character, segment_with_status, settings_from_profile
from app.services.usage import purpose
from app.timeutil import study_day_end, utcnow

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.chats")

MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_WAITING_IMAGES = 12
PAGE_SIZE = 80


async def _require_chat(conn: AsyncConnection, user_id: str, session_id: UUID) -> dict[str, Any]:
    session = await require_session(conn, user_id, str(session_id))
    if session["kind"] != "chat":
        raise HTTPException(status_code=409, detail="this is not a chat")
    return session


@router.get("/chats")
async def list_chats(
    q: Annotated[str, Query(max_length=100)] = "",
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Chats, newest first. ``q`` searches titles and messages."""
    pattern = f"%{q.strip()}%" if q.strip() else None
    cur = await conn.execute(
        "select s.id, s.title, s.topic, s.started_at, s.ended_at, s.mode, s.opened_by, s.unread, "
        "       coalesce(left(hit.text, 160), left(m.text, 160)) as last_message, "
        "       m.created_at as last_message_at "
        "from public.sessions s "
        "join lateral ("
        "  select text, created_at from public.messages "
        "  where session_id = s.id order by id desc limit 1"
        ") m on true "
        "left join lateral ("
        "  select text from public.messages "
        "  where session_id = s.id and %(q)s::text is not null and text ilike %(q)s "
        "  order by id desc limit 1"
        ") hit on true "
        "where s.user_id = %(user)s and s.kind = 'chat' and s.dismissed_at is null "
        "and (%(q)s::text is null or hit.text is not null or s.title ilike %(q)s) "
        "order by s.unread desc, m.created_at desc limit 100",
        {"user": user.id, "q": pattern},
    )
    return {"chats": [{**row, "id": str(row["id"])} for row in await cur.fetchall()]}


@router.post("/chats", status_code=201)
async def start_chat(
    body: ChatStartIn,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """An empty free chat. The learner's first message follows as an ordinary turn."""
    await ensure_user(conn, user.id, user.email)
    character = await get_active_character(
        conn, user.id, str(body.character_id) if body.character_id else None
    )
    await conn.execute(
        "insert into public.sessions (id, user_id, kind, meta) "
        "values (%s, %s, 'chat', %s::jsonb) on conflict (id) do nothing",
        (body.id, user.id, json.dumps({"character_id": str(character["id"])})),
    )
    return {"session": session_public(await _require_chat(conn, user.id, body.id))}


@router.get("/friendship")
async def friendship_status(
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn)
) -> dict:
    character = await get_active_character(conn, user.id)
    return await friendship(conn, user.id, character)


@router.post("/friendship/stories/{story_id}", status_code=201)
async def start_story(
    story_id: int, request: Request,
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn),
) -> dict:
    character = await get_active_character(conn, user.id)
    state = await friendship(conn, user.id, character)
    if not any(s["id"] == story_id and s["available"] for s in state["stories"]):
        raise HTTPException(status_code=404, detail="This story is not available yet.")
    require_llm(request)
    title, opening = STORIES[story_id]
    tokens = await segment_with_status(conn, user.id, opening)
    async with conn.transaction():
        session = await create_session(
            conn, user.id, "chat", title, str(character["id"]), meta={"story_id": story_id}
        )
        await insert_message(conn, user.id, str(session["id"]), "assistant", opening,
                             tokens=tokens, extra={"type": "chat_reply"})
    return {"session": session_public(session)}


@router.post("/chats/roleplay", status_code=201)
async def start_roleplay(
    body: RoleplayIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await ensure_user(conn, user.id, user.email)
    character = await get_active_character(conn, user.id)
    topic = body.topic.strip()
    category = resolve_category(body.category, topic)
    if body.lesson_id:
        scenario = lesson_scene(body.lesson_id)
        if scenario is None:
            raise HTTPException(status_code=404, detail="lesson scene not found")
        require_llm(request)
        topic = scenario["topic"]
        category = resolve_category(scenario["category"], topic)
    else:
        scenario = await _pick_scenario(request, conn, user.id, category, topic)
    session = await create_session(
        conn,
        user.id,
        "chat",
        topic or None,
        str(character["id"]),
        meta={
            "category": category,
            "scenario_id": str(scenario["id"]),
            "scenario": scenario_public(scenario),
        },
        mode="roleplay",
    )
    turn_id = await _open_scene(request, conn, user.id, str(session["id"]))
    return {"session": session_public(session), "turn_id": turn_id}


@router.post("/sessions/{session_id}/scenario")
async def change_scenario(
    session_id: UUID,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _require_chat(conn, user.id, session_id)
    if session["mode"] != "roleplay":
        raise HTTPException(status_code=409, detail="this chat has no scenario")
    meta = dict(session["meta"] or {})
    category = meta.get("category") or resolve_category(None, session["topic"])
    scenario = await _pick_scenario(
        request, conn, user.id, category, session["topic"] or "", meta.get("scenario_id")
    )
    meta.update(scenario_id=str(scenario["id"]), scenario=scenario_public(scenario))
    await conn.execute(
        "update public.sessions set meta = %s::jsonb where id = %s and user_id = %s",
        (json.dumps(meta, ensure_ascii=False), session_id, user.id),
    )
    turn_id = await _open_scene(request, conn, user.id, str(session_id))
    return {"session": session_public({**session, "meta": meta}), "turn_id": turn_id}


async def _pick_scenario(
    request: Request,
    conn: AsyncConnection,
    user_id: str,
    category: str,
    topic: str,
    current_id: str | None = None,
) -> dict[str, Any]:
    llm = require_llm(request)
    level = await scenario_level(conn, user_id)
    with purpose("scenario"):
        if category == "custom":
            return await build_custom_scenario(
                conn, llm, user_id=user_id, topic=topic or "daily life", level=level
            )
        scenario = await choose_scenario(
            conn,
            llm,
            user_id=user_id,
            category=category,
            level=level,
            end_of_day=study_day_end(utcnow(), request.app.state.settings.laoshi_tz),
            exclude_ids=[current_id] if current_id else None,
        )
    if scenario is None:
        raise HTTPException(status_code=422, detail="no scenarios are available for this topic")
    return scenario


async def _open_scene(
    request: Request, conn: AsyncConnection, user_id: str, session_id: str
) -> str:
    """Let the teacher speak first. The client follows the returned turn id."""
    turn_id = uuid4()
    try:
        await open_turn(conn, user_id, session_id, turn_id)
    except TurnBusy as e:
        raise HTTPException(status_code=409, detail="a reply is still arriving") from e
    request.app.state.chat.start(user_id, session_id, turn_id)
    return str(turn_id)


@router.get("/sessions/{session_id}")
async def read_session(
    session_id: UUID,
    before: Annotated[int | None, Query(ge=1)] = None,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """The newest page of messages, or the page before a message id."""
    session = await require_session(conn, user.id, str(session_id))
    await release_expired(conn, str(session_id))
    cur = await conn.execute(
        f"select {MESSAGE_COLUMNS} from public.messages "
        "where session_id = %s and user_id = %s and (%s::bigint is null or id < %s) "
        "order by id desc limit %s",
        (session_id, user.id, before, before, PAGE_SIZE + 1),
    )
    rows = await cur.fetchall()
    cur = await conn.execute(
        "select id, status, error from public.chat_turns where session_id = %s "
        "order by created_at desc limit 1",
        (session_id,),
    )
    last_turn = await cur.fetchone()
    messages = [message_public(row) for row in reversed(rows[:PAGE_SIZE])]
    return {
        "session": session_public(session),
        "messages": await with_images(conn, messages),
        "has_more": len(rows) > PAGE_SIZE,
        "last_turn": last_turn and {
            "id": str(last_turn["id"]), "status": last_turn["status"],
            "error": last_turn["error"], "detail": FAILURES.get(last_turn["error"]),
        },
    }


@router.post("/sessions/{session_id}/turns")
async def send_turn(
    session_id: UUID,
    body: TurnIn,
    request: Request,
    user: AuthUser = Depends(current_user),
) -> StreamingResponse:
    """Send a message and stream the reply as NDJSON.

    Posting the same turn id again never sends twice. It follows or replays that turn.
    """
    require_llm(request)
    # Not a request-scoped connection: the stream would hold it for the whole reply.
    async with request.app.state.db.pool.connection() as conn:
        profile = await ensure_user(conn, user.id, user.email)
        session = await _require_chat(conn, user.id, session_id)
        if session["ended_at"] is not None:
            raise HTTPException(status_code=409, detail="reopen this chat before writing")
        if message := boundary(body.text):
            raise HTTPException(422, detail=message)
        model = settings_from_profile(profile)["llm_model"]
        if body.image_ids:
            if model and model != request.app.state.settings.deepseek_vision_model:
                raise HTTPException(status_code=422, detail=f"{model} cannot read images")
            cur = await conn.execute(
                "select count(*) as n from public.chat_images where user_id = %s and id = any(%s)",
                (user.id, body.image_ids),
            )
            if (await cur.fetchone())["n"] != len(set(body.image_ids)):
                raise HTTPException(status_code=422, detail="an attached image is missing")
        try:
            opened = await open_turn(
                conn,
                user.id,
                str(session_id),
                body.turn_id,
                text=body.text.strip(),
                image_ids=body.image_ids,
            )
        except TurnBusy as e:
            raise HTTPException(status_code=409, detail="a reply is still arriving") from e
        if opened:
            await conn.execute(
                "update public.sessions set unread = false where id = %s", (session_id,)
            )
        else:
            turn = await get_turn(conn, user.id, body.turn_id)
            if turn is None or turn["session_id"] != session_id:
                raise HTTPException(status_code=409, detail="this turn belongs to another chat")
    if opened:
        request.app.state.chat.start(user.id, str(session_id), body.turn_id)
    return _ndjson(request, user.id, body.turn_id)


@router.get("/turns/{turn_id}")
async def follow_turn(
    turn_id: UUID, request: Request, user: AuthUser = Depends(current_user)
) -> StreamingResponse:
    """Reconnect to a turn from any device."""
    async with request.app.state.db.pool.connection() as conn:
        if await get_turn(conn, user.id, turn_id) is None:
            raise HTTPException(status_code=404, detail="turn not found")
    return _ndjson(request, user.id, turn_id)


def _ndjson(request: Request, user_id: str, turn_id: UUID) -> StreamingResponse:
    async def lines():
        async for event in request.app.state.chat.events(user_id, turn_id):
            yield json.dumps(jsonable_encoder(event), ensure_ascii=False) + "\n"

    return StreamingResponse(
        lines(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.patch("/sessions/{session_id}")
async def rename_session(
    session_id: UUID,
    body: SessionPatch,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _require_chat(conn, user.id, session_id)
    title = user_title(body.title)
    if not title:
        raise HTTPException(status_code=422, detail="title cannot be empty")
    await conn.execute(
        "update public.sessions set title = %s where id = %s and user_id = %s",
        (title, session_id, user.id),
    )
    return {"session": session_public({**session, "title": title})}


@router.delete("/sessions/{session_id}")
async def remove_chat(
    session_id: UUID,
    request: Request,
    forget: bool = False,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Delete a chat. ``forget`` also removes what the teacher learned from it."""
    found, audio = await delete_chat(conn, user.id, str(session_id), forget=forget)
    if not found:
        raise HTTPException(status_code=404, detail="session not found")
    for name in audio:
        request.app.state.speech.store.delete_private(user.id, name)
    return {"deleted": True, "forgotten": forget}


@router.post("/sessions/{session_id}/reopen")
async def reopen_session(
    session_id: UUID,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _require_chat(conn, user.id, session_id)
    await conn.execute(
        "update public.sessions set ended_at = null, meta = (meta - 'end_corrections') "
        "where id = %s and user_id = %s",
        (session_id, user.id),
    )
    return {"session": session_public({**session, "ended_at": None})}


@router.post("/sessions/{session_id}/read")
async def mark_read(
    session_id: UUID,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await _require_chat(conn, user.id, session_id)
    await conn.execute(
        "update public.sessions set unread = false where id = %s and user_id = %s",
        (session_id, user.id),
    )
    return {"unread": False}


@router.get("/teacher-thread")
async def teacher_thread(
    user: AuthUser = Depends(current_user), conn: AsyncConnection = Depends(get_conn)
) -> dict:
    """The unread chat the teacher opened, if any. Home and Chat show the same one."""
    cur = await conn.execute(
        "select s.id, m.text, m.translation, m.tokens, m.expression from public.sessions s "
        "join public.messages m on m.session_id = s.id "
        "where s.user_id = %s and s.opened_by = 'teacher' and s.unread "
        "and s.dismissed_at is null order by s.started_at desc, m.id limit 1",
        (user.id,),
    )
    row = await cur.fetchone()
    return {"thread": {**row, "id": str(row["id"])} if row else None}


@router.post("/sessions/{session_id}/dismiss")
async def dismiss_thread(
    session_id: UUID,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Put away a chat the teacher opened. It makes the next one wait longer."""
    cur = await conn.execute(
        "update public.sessions set dismissed_at = now(), unread = false "
        "where id = %s and user_id = %s and opened_by = 'teacher' returning 1",
        (session_id, user.id),
    )
    if await cur.fetchone() is None:
        raise HTTPException(status_code=404, detail="session not found")
    return {"dismissed": True}


@router.post("/messages/{message_id}/audio")
async def message_audio(
    message_id: int,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Speak one bubble on demand and remember the recording."""
    cur = await conn.execute(
        "select m.text, m.audio_url, s.meta from public.messages m "
        "join public.sessions s on s.id = m.session_id "
        "where m.id = %s and m.user_id = %s and m.role = 'assistant'",
        (message_id, user.id),
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="message not found")
    if row["audio_url"]:
        return {"audio_url": row["audio_url"]}
    character = await get_active_character(
        conn, user.id, (row["meta"] or {}).get("character_id")
    )
    settings = settings_from_profile(await ensure_user(conn, user.id, user.email))
    name = await request.app.state.speech.tts(
        text=row["text"],
        voice_id=character["voice_id"],
        provider=settings["tts_provider"],
        owner=user.id,
    )
    url = audio_url(name)
    await conn.execute(
        "update public.messages set audio_url = %s where id = %s", (url, message_id)
    )
    return {"audio_url": url}


@router.post("/images", status_code=201)
async def upload_image(
    image: UploadFile = File(...),
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    data = await image.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="images can be at most 12 MB")
    cur = await conn.execute(
        "select count(*) as n from public.chat_images where user_id = %s and message_id is null",
        (user.id,),
    )
    if (await cur.fetchone())["n"] >= MAX_WAITING_IMAGES:
        raise HTTPException(status_code=429, detail="send or remove your attached images first")
    try:
        content, width, height = await run_in_threadpool(prepare_image, data)
    except ImageError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    cur = await conn.execute(
        "insert into public.chat_images (user_id, media_type, content, width, height) "
        "values (%s, 'image/jpeg', %s, %s, %s) returning id",
        (user.id, content, width, height),
    )
    image_id = str((await cur.fetchone())["id"])
    return {"id": image_id, "url": f"/api/images/{image_id}", "width": width, "height": height}


@router.get("/images/{image_id}")
async def read_image(
    image_id: UUID,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> Response:
    cur = await conn.execute(
        "select media_type, content from public.chat_images where id = %s and user_id = %s",
        (image_id, user.id),
    )
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="image not found")
    return Response(
        bytes(row["content"]),
        media_type=row["media_type"],
        headers={"Cache-Control": "private, no-store"},
    )


@router.delete("/images/{image_id}", status_code=204)
async def discard_image(
    image_id: UUID,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> None:
    """Remove an attachment that was not sent."""
    await conn.execute(
        "delete from public.chat_images where id = %s and user_id = %s and message_id is null",
        (image_id, user.id),
    )
