from fastapi import APIRouter, Depends, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_llm
from app.schemas import ReaderIn, ReaderText
from app.services.context import build_prompt_context, prompt_materials
from app.services.generation import complete_validated
from app.services.prompts import mode_reader
from app.services.sessions import create_session, insert_message
from app.services.store import ensure_user, get_active_character, settings_from_profile
from app.timeutil import utcnow

router = APIRouter(prefix="/api")


@router.post("/reader")
async def generate_reader(
    body: ReaderIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    require_llm(request)
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await get_active_character(conn, user.id)
    context = await build_prompt_context(
        conn,
        user.id,
        character=character,
        settings=settings,
        topic=body.topic,
        now=utcnow(),
        tz=request.app.state.settings.laoshi_tz,
    )
    memories, mistakes = await prompt_materials(
        conn, user.id, request.app.state.embedder, body.topic
    )
    system = context.system_prompt(
        character=character,
        memories=memories,
        mistakes=mistakes,
        mode=mode_reader(topic=body.topic, length=body.length),
    )
    value, tokens, result = await complete_validated(
        llm=request.app.state.llm,
        conn=conn,
        user_id=user.id,
        context=context,
        schema=ReaderText,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": "Write the text now."},
        ],
        get_text=lambda v: v.text,
        temperature=0.7,
        max_tokens=700,
        model=settings.get("llm_model") or None,
    )
    session = await create_session(
        conn, user.id, "reader", body.topic, str(character["id"]), meta={"length": body.length}
    )
    await insert_message(
        conn,
        user.id,
        str(session["id"]),
        "assistant",
        value.text,
        tokens=tokens,
        expression="neutral",
        extra={
            "type": "reader",
            "title": value.title,
            "validation": {
                "passed": result.passed,
                "ratio": result.ratio,
                "unknown_count": result.unknown_count,
                "allowance": result.allowance,
            },
        },
    )
    await conn.execute(
        "update public.sessions set ended_at = now(), summary = %s where id = %s and user_id = %s",
        (value.title or None, session["id"], user.id),
    )
    return {
        "session_id": str(session["id"]),
        "title": value.title,
        "text": value.text,
        "tokens": tokens,
        "validation": {
            "passed": result.passed,
            "ratio": result.ratio,
            "unknown_count": result.unknown_count,
            "allowance": result.allowance,
        },
    }
