"""Idle-line pools for the home screen (PLAN 5.8)."""

from __future__ import annotations

import logging
from datetime import datetime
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
DAILY_REFRESH = 4
POOL_MAX = 24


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
    for line, tokens, result in zip(value.lines, token_lists, results):
        if result.passed:
            valid.append(
                {
                    "text": line.text.strip(),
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


async def _pool_info(
    conn: AsyncConnection, user_id: str, band: int, character_id: str
) -> tuple[int, datetime | None]:
    cur = await conn.execute(
        "select count(*) as n, max(created_at) as newest from public.idle_lines "
        "where user_id = %s and hsk_band = %s and character_id = %s",
        (user_id, band, character_id),
    )
    row = await cur.fetchone()
    return int(row["n"]), row["newest"]


async def ensure_pool(
    request,
    conn: AsyncConnection,
    user_id: str,
    band: int,
    character: dict[str, Any],
    settings: dict[str, Any],
) -> None:
    count, newest = await _pool_info(conn, user_id, band, str(character["id"]))
    tz = request.app.state.settings.laoshi_tz
    if count == 0:
        lines = await _generate(request, conn, user_id, band, character, settings, INITIAL_BATCH)
        if not lines:
            raise IdleError("the model did not produce a valid idle line")
        await _insert_lines(conn, user_id, band, str(character["id"]), lines[:POOL_MAX])
        return

    today = study_day(datetime.now(ZoneInfo("UTC")), tz)
    newest_day = study_day(newest.astimezone(ZoneInfo("UTC")), tz) if newest else today
    if newest_day >= today:
        return

    lines = await _generate(request, conn, user_id, band, character, settings, DAILY_REFRESH)
    if not lines:
        return
    # Refresh part of the pool: drop the least-used/oldest lines, then add new ones.
    async with conn.transaction():
        await conn.execute(
            "delete from public.idle_lines where id in ("
            "  select id from public.idle_lines "
            "  where user_id = %s and hsk_band = %s and character_id = %s "
            "  order by used_count asc, created_at asc limit %s"
            ")",
            (user_id, band, str(character["id"]), len(lines)),
        )
        for line in lines:
            await conn.execute(
                    "insert into public.idle_lines "
                    "(user_id, hsk_band, character_id, text, translation, tokens, expression) "
                    "values (%s, %s, %s, %s, %s, %s::jsonb, %s)",
                    (
                        user_id,
                        band,
                        str(character["id"]),
                        line["text"],
                        line["translation"],
                        _json(line["tokens"]),
                    line["expression"],
                ),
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
        "order by used_count asc, random() limit 1",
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
