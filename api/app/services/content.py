"""Reviewed lessons and readings that ship with the app and work without AI."""

from __future__ import annotations

import copy
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from psycopg import AsyncConnection

from app.services.serializers import word_public
from app.services.store import segment_with_status

CONTENT_DIR = Path(__file__).resolve().parents[1] / "content"


@lru_cache
def _load(name: str) -> dict[str, dict[str, Any]]:
    items = json.loads((CONTENT_DIR / f"{name}.json").read_text(encoding="utf-8"))
    return {item["id"]: item for item in items}


def lessons() -> dict[str, dict[str, Any]]:
    return _load("lessons")


def readings() -> dict[str, dict[str, Any]]:
    return _load("readings")


async def _with_tokens(conn: AsyncConnection, user_id: str, value: Any) -> None:
    """Add word tokens next to every ``zh`` text, in place."""
    if isinstance(value, list):
        for item in value:
            await _with_tokens(conn, user_id, item)
    elif isinstance(value, dict):
        for item in value.values():
            await _with_tokens(conn, user_id, item)
        for source, target in (("zh", "tokens"), ("say", "say_tokens")):
            if source in value:
                value[target] = await segment_with_status(conn, user_id, value[source])


async def dictionary_words(conn: AsyncConnection, hanzi: list[str]) -> list[dict[str, Any]]:
    """The main dictionary entry for each word, in the given order."""
    cur = await conn.execute(
        "select distinct on (hanzi) * from public.words where hanzi = any(%s) "
        "order by hanzi, (hsk_band is null), hsk_band, id",
        (hanzi,),
    )
    found = {row["hanzi"]: word_public(row) for row in await cur.fetchall()}
    return [found[word] for word in hanzi if word in found]


async def full_item(
    conn: AsyncConnection, user_id: str, item: dict[str, Any]
) -> dict[str, Any]:
    """Everything a device needs to use this lesson or reading offline."""
    item = copy.deepcopy(item)
    await _with_tokens(conn, user_id, item)
    item["words"] = await dictionary_words(conn, item["words"])
    return item
