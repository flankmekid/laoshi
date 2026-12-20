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


def letters() -> dict[str, dict[str, Any]]:
    """One letter for each band, by band number."""
    return _load("letters")


def legacy_steps(lesson: dict[str, Any]) -> list[str]:
    """Step ids in the order that clients without step ids count them."""
    return lesson.get("legacy_steps") or [step["id"] for step in lesson["steps"]]


def step_index(lesson: dict[str, Any], step: int, step_id: str | None) -> int:
    ids = [item["id"] for item in lesson["steps"]]
    if step_id is None:
        legacy = legacy_steps(lesson)
        step_id = legacy[min(step, len(legacy) - 1)]
    return ids.index(step_id) if step_id in ids else min(step, len(ids) - 1)


def step_results(lesson: dict[str, Any], results: dict[str, bool]) -> dict[str, bool]:
    """Name results by step id, including those an older client stored by position."""
    legacy = legacy_steps(lesson)
    return {
        legacy[int(key)] if key.isdigit() and int(key) < len(legacy) else key: right
        for key, right in results.items()
    }


def lesson_part(lesson: dict[str, Any], index: int) -> dict[str, Any] | None:
    """The titled part of a longer lesson that holds this step."""
    titles = [step["part"] for step in lesson["steps"] if "part" in step]
    number = sum("part" in step for step in lesson["steps"][: index + 1])
    return {"number": number, "of": len(titles), "title": titles[number - 1]} if number else None


def lesson_scene(lesson_id: str) -> dict[str, Any] | None:
    """Keep the live conversation anchored to the authored exchange."""
    lesson = lessons().get(lesson_id)
    if not lesson:
        return None
    step = next((s for s in lesson["steps"] if s["kind"] == "roleplay"), None)
    if not step:
        return None
    opening = step["exchanges"][0]["them"]["zh"]
    return {
        "id": f"lesson:{lesson_id}",
        "topic": step["topic"],
        "category": step["category"],
        "setting": step["setting"],
        "laoshi_role": f"The person who opens this exchange with “{opening}”",
        "user_role": "The person responding to the opening line",
        "goal": lesson["summary"],
        "key_words": lesson["words"],
        "hsk_band": lesson.get("band", 1),
        "source": "lesson",
    }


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
