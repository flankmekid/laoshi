"""Background work: memory extraction, conversations the teacher opens, and cleanup."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from psycopg import AsyncConnection

from app.schemas import ChatReply
from app.services.chat import release_expired
from app.services.context import build_prompt_context, prompt_materials
from app.services.extraction import drop_unanswered, extract_session, inactive_chat_sessions
from app.services.generation import complete_validated
from app.services.friendship import friendship, guidance
from app.services.prompts import mode_teacher_thread
from app.services.sessions import create_session, insert_message
from app.services.store import get_active_character, get_profile, settings_from_profile
from app.services.usage import BudgetExceeded, PriceUnknown, billing
from app.timeutil import utcnow

log = logging.getLogger("laoshi.worker")

SWEEP_SECONDS = 60
THREAD_GAP_DAYS = 4
GAP_AFTER_DISMISSAL_DAYS = 14
ACTIVE_WITHIN_DAYS = 14


async def extraction_sweep(state: Any) -> int:
    """Extract every inactive chat with unread messages. Returns how many ran."""
    done = 0
    async with state.db.pool.connection() as conn:
        for row in await inactive_chat_sessions(conn, now=utcnow()):
            user_id = str(row["user_id"])
            settings = settings_from_profile(await get_profile(conn, user_id))
            try:
                with billing(user_id, "extraction"):
                    await extract_session(
                        conn,
                        llm=state.llm,
                        embedder=state.embedder,
                        user_id=user_id,
                        session_id=str(row["id"]),
                        memory_enabled=settings["memory_enabled"],
                        model=settings["llm_model"] or None,
                    )
                done += 1
            except (BudgetExceeded, PriceUnknown) as e:
                log.info("extraction waits for tomorrow: %s", e)
            except Exception:  # noqa: BLE001 - one broken chat must not stop the others
                log.exception("memory extraction failed for session %s", row["id"])
    return done


async def users_for_threads(conn: AsyncConnection) -> list[str]:
    """Recently active learners with no open invitation and a long enough quiet gap."""
    cur = await conn.execute(
        "select p.user_id from public.profiles p "
        "where coalesce((p.settings ->> 'onboarding_completed')::boolean, false) "
        "and coalesce((p.settings ->> 'teacher_messages')::boolean, true) "
        "and exists (select 1 from public.messages m where m.user_id = p.user_id "
        "  and m.role = 'user' and m.created_at > now() - make_interval(days => %s)) "
        "and not exists (select 1 from public.sessions s where s.user_id = p.user_id "
        "  and s.opened_by = 'teacher' and (s.unread or s.started_at > now() "
        "    - make_interval(days => case when s.dismissed_at is null then %s else %s end))) "
        "limit 20",
        (ACTIVE_WITHIN_DAYS, THREAD_GAP_DAYS, GAP_AFTER_DISMISSAL_DAYS),
    )
    return [str(row["user_id"]) for row in await cur.fetchall()]


async def open_teacher_thread(state: Any, conn: AsyncConnection, user_id: str) -> str:
    settings = settings_from_profile(await get_profile(conn, user_id))
    character = await get_active_character(conn, user_id)
    context = await build_prompt_context(
        conn,
        user_id,
        character=character,
        settings=settings,
        topic="",
        now=utcnow(),
        tz=state.settings.laoshi_tz,
    )
    memories, _ = await prompt_materials(conn, user_id, state.embedder, "interests and plans")
    system = context.system_prompt(
        character=character,
        memories=memories,
        mistakes=[],
        mode=mode_teacher_thread(due=context.document["targets"]),
        familiarity=settings["familiarity"],
    )
    system += guidance(await friendship(conn, user_id, character), settings["familiarity"])
    value, tokens, _ = await complete_validated(
        llm=state.llm,
        conn=conn,
        user_id=user_id,
        context=context,
        schema=ChatReply,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": "Write the message now."},
        ],
        get_text=lambda reply: reply.reply,
        max_tokens=300,
        model=settings["llm_model"] or None,
    )
    async with conn.transaction():
        session = await create_session(
            conn, user_id, "chat", None, str(character["id"]), opened_by="teacher"
        )
        await insert_message(
            conn,
            user_id,
            str(session["id"]),
            "assistant",
            value.reply,
            tokens=tokens,
            translation=value.translation or None,
            expression=value.expression,
            extra={"type": "chat_reply"},
        )
    return str(session["id"])


async def teacher_sweep(state: Any) -> int:
    opened = 0
    async with state.db.pool.connection() as conn:
        for user_id in await users_for_threads(conn):
            try:
                with billing(user_id, "teacher_thread"):
                    await open_teacher_thread(state, conn, user_id)
                opened += 1
            except (BudgetExceeded, PriceUnknown):
                continue
            except Exception:  # noqa: BLE001
                log.exception("opening a teacher thread failed")
    return opened


async def cleanup(state: Any) -> None:
    async with state.db.pool.connection() as conn:
        await release_expired(conn)
        await drop_unanswered(conn)
        await conn.execute(
            "delete from public.chat_images where message_id is null "
            "and created_at < now() - interval '1 day'"
        )


async def worker(state: Any, interval_seconds: float = SWEEP_SECONDS) -> None:
    while True:
        jobs = [cleanup]
        if state.llm is not None:
            jobs += [extraction_sweep, teacher_sweep]
        for job in jobs:
            try:
                await job(state)
            except Exception:  # noqa: BLE001 - the next sweep tries again
                log.exception("background job %s failed", job.__name__)
        await asyncio.sleep(interval_seconds)
