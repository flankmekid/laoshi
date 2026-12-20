"""Scenario pools for topic chats, stored in the database.

Seed scenarios are shared rows; generated and custom scenarios belong to one
user. Selection filters by level, avoids recent scenarios, and prefers
scenarios whose key words are due or new today.
"""

from __future__ import annotations

import json
import logging
import random
from datetime import datetime
from typing import Any, Iterable

from psycopg import AsyncConnection

from app.schemas import MAX_BAND, ScenarioBatch, ScenarioDraft
from app.services.llm import LLMClient
from app.services.progress import compute_user_estimate
from app.services.prompts import mode_scenario_custom, mode_scenario_pool
from app.services.store import get_profile

log = logging.getLogger("laoshi.scenarios")

FIXED_CATEGORIES = (
    "daily", "technology", "food", "travel", "school",
    "friends", "stories", "shopping", "making", "culture", "work",
)
# Category names that say too little on their own in a generation prompt.
SUBJECTS = {
    "stories": "films, music, games and books",
    "making": "cooking, drawing, photography, repairs and coding",
    "culture": "Chinese festivals, manners, poetry and customs",
}
TOPIC_CATEGORIES = {
    "daily vocabulary": "daily",
    "daily": "daily",
    "daily life": "daily",
    "technology": "technology",
    "tech": "technology",
    "food": "food",
    "travel": "travel",
    "school": "school",
    "friends": "friends",
    "stories": "stories",
    "shopping": "shopping",
    "making": "making",
    "culture": "culture",
    "work": "work",
    "custom": "custom",
}
_SCENARIO_COLUMNS = (
    "id, user_id, category, setting, laoshi_role, user_role, goal, key_words, "
    "hsk_band, source"
)
POOL_REFILL_THRESHOLD = 4
GENERATE_COUNT = 8


def resolve_category(category: str | None, topic: str | None) -> str:
    for value in (category, topic):
        key = (value or "").strip().casefold()
        if key in TOPIC_CATEGORIES:
            return TOPIC_CATEGORIES[key]
    return "custom"


def scenario_public(row: dict[str, Any]) -> dict[str, Any]:
    words = row.get("key_words") or []
    if isinstance(words, str):
        try:
            words = json.loads(words)
        except ValueError:
            words = []
    return {
        "id": str(row["id"]),
        "category": row.get("category") or "custom",
        "setting": row.get("setting") or "",
        "laoshi_role": row.get("laoshi_role") or "",
        "user_role": row.get("user_role") or "",
        "goal": row.get("goal") or "",
        "key_words": [str(word) for word in words if str(word).strip()],
        "hsk_band": int(row.get("hsk_band") or 1),
        "source": row.get("source") or "seed",
    }


def clean_scenario_draft(draft: ScenarioDraft, level: int) -> dict[str, Any] | None:
    """Keep only drafts that fit the user's band and have the required fields."""
    band = max(1, min(MAX_BAND, int(draft.hsk_band or 1)))
    if band > level:
        return None
    words: list[str] = []
    for raw in draft.key_words:
        word = str(raw).strip()
        if word and word not in words:
            words.append(word)
    if not words:
        return None
    setting = draft.setting.strip()
    if not setting:
        return None
    return {
        "setting": setting[:180],
        "laoshi_role": draft.laoshi_role.strip()[:80],
        "user_role": draft.user_role.strip()[:80],
        "goal": draft.goal.strip()[:240],
        "key_words": words[:10],
        "hsk_band": band,
    }


def fallback_custom_scenario(topic: str, level: int) -> dict[str, Any]:
    clean = (topic or "daily life").strip()[:180] or "daily life"
    return {
        "setting": clean,
        "laoshi_role": "tutor",
        "user_role": "student",
        "goal": f"Talk about {clean} in simple Mandarin",
        "key_words": [],
        "hsk_band": max(1, min(MAX_BAND, level)),
    }


def eligible_scenarios(
    rows: Iterable[dict[str, Any]],
    level: int,
    excluded_ids: Iterable[str] | None = None,
) -> list[dict[str, Any]]:
    excluded = {str(item) for item in (excluded_ids or [])}
    return [
        row
        for row in rows
        if int(row.get("hsk_band") or 1) <= level and str(row["id"]) not in excluded
    ]


def scenario_score(row: dict[str, Any], due_hanzi: set[str]) -> int:
    words = row.get("key_words") or []
    if isinstance(words, str):
        try:
            words = json.loads(words)
        except ValueError:
            words = []
    return sum(1 for word in words if str(word) in due_hanzi)


def pick_scenario(
    rows: Iterable[dict[str, Any]],
    due_hanzi: set[str],
    rng: random.Random | None = None,
) -> dict[str, Any] | None:
    options = list(rows)
    if not options:
        return None
    rng = rng or random.Random()
    return min(
        options,
        key=lambda row: (
            -scenario_score(row, due_hanzi),
            -int(row.get("hsk_band") or 1),
            rng.random(),
        ),
    )


async def scenario_level(conn: AsyncConnection, user_id: str) -> int:
    estimate = await compute_user_estimate(conn, user_id)
    profile = await get_profile(conn, user_id)
    placement = int(((profile.get("settings") or {}).get("placement_band")) or 0)
    return max(1, min(MAX_BAND, max(estimate.level, placement)))


async def due_or_new_hanzi(
    conn: AsyncConnection, user_id: str, end_of_day: datetime
) -> set[str]:
    cur = await conn.execute(
        "select distinct w.hanzi "
        "from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and (uw.due < %s or uw.reps = 0)",
        (user_id, end_of_day),
    )
    return {row["hanzi"] for row in await cur.fetchall()}


async def recent_scenario_ids(
    conn: AsyncConnection,
    user_id: str,
    category: str,
    limit: int = 5,
) -> list[str]:
    cur = await conn.execute(
        "select meta ->> 'scenario_id' as scenario_id "
        "from public.sessions "
        "where user_id = %s and kind = 'chat' and meta ->> 'category' = %s "
        "order by started_at desc, id desc limit %s",
        (user_id, category, limit),
    )
    return [
        str(row["scenario_id"])
        for row in await cur.fetchall()
        if row.get("scenario_id")
    ]


async def _candidates(
    conn: AsyncConnection, user_id: str, category: str, level: int
) -> list[dict[str, Any]]:
    cur = await conn.execute(
        f"select {_SCENARIO_COLUMNS} from public.chat_scenarios "
        "where category = %s and hsk_band <= %s "
        "and (user_id = %s or user_id is null) "
        "order by hsk_band, created_at, id",
        (category, level, user_id),
    )
    return list(await cur.fetchall())


async def _insert_scenario(
    conn: AsyncConnection,
    *,
    user_id: str | None,
    category: str,
    data: dict[str, Any],
    source: str,
) -> dict[str, Any]:
    cur = await conn.execute(
        "insert into public.chat_scenarios "
        "(user_id, category, setting, laoshi_role, user_role, goal, key_words, "
        "hsk_band, source) "
        "values (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s) "
        f"returning {_SCENARIO_COLUMNS}",
        (
            user_id,
            category,
            data["setting"],
            data["laoshi_role"],
            data["user_role"],
            data["goal"],
            json.dumps(data.get("key_words") or [], ensure_ascii=False),
            int(data.get("hsk_band") or 1),
            source,
        ),
    )
    return await cur.fetchone()


async def generate_extra_scenarios(
    conn: AsyncConnection,
    llm: LLMClient,
    *,
    user_id: str,
    category: str,
    level: int,
    existing_settings: list[str],
) -> int:
    """One batch LLM call, filtered to the user's level, then stored."""
    try:
        batch = await llm.complete_json(
            [
                {
                    "role": "system",
                    "content": mode_scenario_pool(
                        category=SUBJECTS.get(category, category),
                        level=level,
                        count=GENERATE_COUNT,
                        existing=existing_settings,
                    ),
                },
                {"role": "user", "content": "Generate the scenarios now."},
            ],
            ScenarioBatch,
            temperature=0.8,
            max_tokens=1800,
        )
    except Exception:  # noqa: BLE001 - scenario generation is optional
        log.exception("scenario generation failed for %s", category)
        return 0
    seen = {item.strip().casefold() for item in existing_settings}
    saved = 0
    for draft in batch.scenarios:
        cleaned = clean_scenario_draft(draft, level)
        if cleaned is None:
            continue
        key = cleaned["setting"].casefold()
        if key in seen:
            continue
        seen.add(key)
        await _insert_scenario(
            conn,
            user_id=user_id,
            category=category,
            data=cleaned,
            source="generated",
        )
        saved += 1
    return saved


async def choose_scenario(
    conn: AsyncConnection,
    llm: LLMClient | None,
    *,
    user_id: str,
    category: str,
    level: int,
    end_of_day: datetime,
    exclude_ids: Iterable[str] | None = None,
) -> dict[str, Any] | None:
    recent = await recent_scenario_ids(conn, user_id, category, 5)
    excluded = set(recent) | {str(item) for item in (exclude_ids or [])}
    rows = await _candidates(conn, user_id, category, level)
    usable = eligible_scenarios(rows, level, excluded)
    if len(usable) < POOL_REFILL_THRESHOLD and llm is not None:
        existing = [str(row.get("setting") or "") for row in rows]
        await generate_extra_scenarios(
            conn,
            llm,
            user_id=user_id,
            category=category,
            level=level,
            existing_settings=existing,
        )
        rows = await _candidates(conn, user_id, category, level)
        usable = eligible_scenarios(rows, level, excluded)
    if not usable:
        # If every scenario is recent, reuse one rather than failing the chat.
        usable = eligible_scenarios(rows, level)
    if not usable:
        return None
    due = await due_or_new_hanzi(conn, user_id, end_of_day)
    return pick_scenario(usable, due)


async def build_custom_scenario(
    conn: AsyncConnection,
    llm: LLMClient | None,
    *,
    user_id: str,
    topic: str,
    level: int,
) -> dict[str, Any]:
    cleaned: dict[str, Any] | None = None
    if llm is not None:
        try:
            draft = await llm.complete_json(
                [
                    {
                        "role": "system",
                        "content": mode_scenario_custom(topic=topic, level=level),
                    },
                    {"role": "user", "content": "Build the scenario now."},
                ],
                ScenarioDraft,
                temperature=0.7,
                max_tokens=500,
            )
            cleaned = clean_scenario_draft(draft, level)
            if cleaned is None:
                cleaned = clean_scenario_draft(
                    draft.model_copy(update={"hsk_band": level}), level
                )
        except Exception:  # noqa: BLE001 - fall back to a simple scenario
            log.exception("custom scenario generation failed")
    if cleaned is None:
        cleaned = fallback_custom_scenario(topic, level)
    cleaned["hsk_band"] = max(1, min(MAX_BAND, level))
    return await _insert_scenario(
        conn,
        user_id=user_id,
        category="custom",
        data=cleaned,
        source="custom",
    )
