import json

from fastapi import APIRouter, Depends, HTTPException
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import CharacterIn, CharacterPatch
from app.services.context import normalize_style
from app.services.serializers import character_out
from app.services.store import ensure_user

router = APIRouter(prefix="/api")

_CHARACTER_COLUMNS = (
    "id, user_id, name, personality, teaching_style, voice_id, avatar_parts, active, created_at"
)


@router.get("/characters")
async def list_characters(
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await ensure_user(conn, user.id, user.email)
    cur = await conn.execute(
        f"select {_CHARACTER_COLUMNS} from public.characters where user_id = %s "
        "order by active desc, created_at asc",
        (user.id,),
    )
    return {"characters": [character_out(row) for row in await cur.fetchall()]}


@router.post("/characters", status_code=201)
async def create_character(
    body: CharacterIn,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await ensure_user(conn, user.id, user.email)
    async with conn.transaction():
        cur = await conn.execute(
            "insert into public.characters "
            "(user_id, name, personality, teaching_style, voice_id, avatar_parts, active) "
            "values (%s, %s, %s, %s::jsonb, %s, %s::jsonb, "
            "not exists (select 1 from public.characters where user_id = %s and active)) "
            f"returning {_CHARACTER_COLUMNS}",
            (
                user.id,
                body.name.strip(),
                body.personality,
                json.dumps(body.teaching_style.model_dump()),
                body.voice_id,
                json.dumps(body.avatar_parts),
                user.id,
            ),
        )
        row = await cur.fetchone()
    return character_out(row)


@router.patch("/characters/{character_id}")
async def patch_character(
    character_id: str,
    body: CharacterPatch,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    await ensure_user(conn, user.id, user.email)
    cur = await conn.execute(
        f"select {_CHARACTER_COLUMNS} from public.characters "
        "where id = %s and user_id = %s for update",
        (character_id, user.id),
    )
    existing = await cur.fetchone()
    if existing is None:
        raise HTTPException(status_code=404, detail="character not found")

    fields = body.model_fields_set
    name = body.name.strip() if "name" in fields and body.name is not None else existing["name"]
    if not name:
        raise HTTPException(status_code=422, detail="name cannot be empty")
    personality = (
        body.personality if "personality" in fields and body.personality is not None
        else existing["personality"]
    )
    style = (
        body.teaching_style.model_dump()
        if "teaching_style" in fields and body.teaching_style is not None
        else normalize_style(existing)
    )
    voice_id = body.voice_id if "voice_id" in fields else existing["voice_id"]
    avatar_parts = (
        body.avatar_parts if "avatar_parts" in fields and body.avatar_parts is not None
        else existing["avatar_parts"]
    )
    active = body.active if "active" in fields and body.active is not None else existing["active"]

    async with conn.transaction():
        if active:
            await conn.execute(
                "update public.characters set active = false "
                "where user_id = %s and id <> %s and active",
                (user.id, character_id),
            )
        cur = await conn.execute(
            "update public.characters set name = %s, personality = %s, teaching_style = %s::jsonb, "
            "voice_id = %s, avatar_parts = %s::jsonb, active = %s "
            f"where id = %s and user_id = %s returning {_CHARACTER_COLUMNS}",
            (
                name,
                personality,
                json.dumps(style),
                voice_id,
                json.dumps(avatar_parts or {}),
                bool(active),
                character_id,
                user.id,
            ),
        )
        row = await cur.fetchone()
    return character_out(row)
