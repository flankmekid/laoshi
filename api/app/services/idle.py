"""Idle-line pools for the home screen (PLAN 5.8)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from psycopg import AsyncConnection

from app.services.context import build_prompt_context
from app.services.generation import complete_validated_many
from app.services.prompts import mode_idle
from app.schemas import IdleBatch
from app.services.usage import purpose
from app.timeutil import study_day

log = logging.getLogger("laoshi.idle")

INITIAL_BATCH = 12
DAILY_REFRESH = 6
POOL_MIN = 12
POOL_MAX = 24
RETRY_AFTER = timedelta(hours=1)

# When each pool last asked for lines. Home polls, so a failing refresh must not run every time.
_asked: dict[tuple[str, int, str], datetime] = {}


class IdleError(RuntimeError):
    pass


async def _generate(
    request,
    conn: AsyncConnection,
    user_id: str,
    band: int,
    character: dict[str, Any],
    settings: dict[str, Any],
    count: int,
    existing: list[str],
) -> list[dict[str, Any]]:
    llm = request.app.state.llm
    if llm is None:
        raise IdleError("LLM is not configured")
    now = datetime.now(ZoneInfo("UTC"))
    context = await build_prompt_context(
        conn,
        user_id,
        character=character,
        settings=settings,
        topic="daily study reminder",
        now=now,
        tz=request.app.state.settings.laoshi_tz,
    )
    system = context.system_prompt(
        character=character,
        memories=[],
        mistakes=[],
        mode=mode_idle(
            band=band,
            known=context.document.get("known") or [],
            due=context.document.get("targets") or [],
            count=count,
            existing=existing,
        ),
    )
    with purpose("idle"):
        value, token_lists, results = await complete_validated_many(
            llm=llm,
            conn=conn,
            user_id=user_id,
            context=context,
            schema=IdleBatch,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": "Write the lines now."},
            ],
            get_texts=lambda v: [line.text for line in v.lines],
            temperature=0.8,
            max_tokens=1200,
            model=settings.get("llm_model") or None,
        )
    valid: list[dict[str, Any]] = []
    seen = set(existing)
    for line, tokens, result in zip(value.lines, token_lists, results):
        text = line.text.strip()
        if text in seen:
            continue
        if result.passed:
            seen.add(text)
            valid.append(
                {
                    "text": text,
                    "translation": line.translation.strip(),
                    "expression": line.expression,
                    "tokens": tokens,
                }
            )
        else:
            log.info("idle line dropped: over allowance (%s/%s)", result.unknown_count, result.allowance)
    return valid


async def _insert_lines(
    conn: AsyncConnection,
    user_id: str,
    band: int,
    character_id: str,
    lines: list[dict[str, Any]],
) -> None:
    if not lines:
        return
    async with conn.transaction():
        for line in lines:
            await conn.execute(
                "insert into public.idle_lines "
                "(user_id, hsk_band, character_id, text, translation, tokens, expression) "
                "values (%s, %s, %s, %s, %s, %s::jsonb, %s)",
                (
                    user_id,
                    band,
                    character_id,
                    line["text"],
                    line["translation"],
                    _json(line["tokens"]),
                    line["expression"],
                ),
            )


async def ensure_pool(
    request,
    conn: AsyncConnection,
    user_id: str,
    band: int,
    character: dict[str, Any],
    settings: dict[str, Any],
) -> None:
    """Fill a short pool and add a few new lines each day. Old lines make room for new ones."""
    pool = (user_id, band, str(character["id"]))
    cur = await conn.execute(
        "select text, created_at from public.idle_lines "
        "where user_id = %s and hsk_band = %s and character_id = %s order by created_at desc",
        pool,
    )
    rows = await cur.fetchall()
    now = datetime.now(ZoneInfo("UTC"))
    if rows:
        tz = request.app.state.settings.laoshi_tz
        fresh = study_day(rows[0]["created_at"], tz) >= study_day(now, tz)
        if fresh and len(rows) >= POOL_MIN:
            return
        if pool in _asked and now - _asked[pool] < RETRY_AFTER:
            return
    _asked[pool] = now

    count = DAILY_REFRESH if len(rows) >= POOL_MIN else INITIAL_BATCH
    try:
        lines = await _generate(
            request, conn, user_id, band, character, settings, count,
            [row["text"] for row in rows],
        )
    except Exception:
        if not rows:
            raise
        log.warning("idle lines were not refreshed", exc_info=True)
        return
    if not lines and not rows:
        raise IdleError("the model did not produce a valid idle line")
    await _insert_lines(conn, *pool, lines)
    await conn.execute(
        "delete from public.idle_lines where id in ("
        "  select id from public.idle_lines "
        "  where user_id = %s and hsk_band = %s and character_id = %s "
        "  order by created_at desc, id desc offset %s"
        ")",
        (*pool, POOL_MAX),
    )


async def serve_line(
    request,
    conn: AsyncConnection,
    user_id: str,
    band: int,
    character: dict[str, Any],
    settings: dict[str, Any],
) -> dict[str, Any]:
    await ensure_pool(request, conn, user_id, band, character, settings)
    cur = await conn.execute(
        "select id, text, translation, tokens, expression, used_count from public.idle_lines "
        "where user_id = %s and hsk_band = %s and character_id = %s "
        "order by last_used asc nulls first, random() limit 1",
        (user_id, band, str(character["id"])),
    )
    row = await cur.fetchone()
    if row is None:
        raise IdleError("no idle lines are available")
    await conn.execute(
        "update public.idle_lines set used_count = used_count + 1, last_used = now() "
        "where id = %s and user_id = %s",
        (row["id"], user_id),
    )
    return {
        "id": row["id"],
        "text": row["text"],
        "translation": row.get("translation") or "",
        "tokens": row["tokens"] or [],
        "expression": row["expression"],
        "band": band,
        "used_count": int(row["used_count"]) + 1,
    }


def _json(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)
