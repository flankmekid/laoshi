"""Build the prompt context (word context, memories, mistakes) for a reply."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from psycopg import AsyncConnection

from app.services.codeswitch import target_ratio
from app.services.estimate import Estimate
from app.services.progress import compute_user_estimate
from app.services.store import (
    active_mistakes,
    known_word_context,
    known_word_ids,
    retrieve_memories,
    target_words,
)
from app.schemas import TeachingStyle
from app.services.embeddings import Embedder
from app.services.llm import LLMClient
from app.timeutil import study_day_end
from app.services.prompts import build_system_prompt


@dataclass
class PromptContext:
    estimate: Estimate
    document: dict[str, Any]
    known_ids: set[int]
    target_ids: set[int]
    ratio: float

    def system_prompt(
        self,
        *,
        character: dict[str, Any],
        memories: list[dict[str, Any]],
        mistakes: list[dict[str, Any]],
        mode: str,
    ) -> str:
        return build_system_prompt(
            character=character,
            word_context=self.document,
            memories=memories,
            mistakes=mistakes,
            mode=mode,
        )


def normalize_style(character: dict[str, Any]) -> dict[str, Any]:
    try:
        return TeachingStyle(**(character.get("teaching_style") or {})).model_dump()
    except Exception:
        return TeachingStyle().model_dump()


async def build_prompt_context(
    conn: AsyncConnection,
    user_id: str,
    *,
    character: dict[str, Any],
    settings: dict[str, Any],
    topic: str,
    now: datetime,
    tz: str,
    extra_targets: list[dict[str, Any]] | None = None,
    end_of_day: datetime | None = None,
) -> PromptContext:
    estimate = await compute_user_estimate(conn, user_id)
    end_of_day = end_of_day or study_day_end(now, tz)
    targets = await target_words(conn, user_id, end_of_day, limit=20)
    if extra_targets:
        have = {t["id"] for t in targets}
        for word in extra_targets:
            if word.get("id") is not None and word["id"] not in have:
                targets.append(
                    {
                        "id": word["id"],
                        "hanzi": word["hanzi"],
                        "pinyin": word.get("pinyin", ""),
                        "meanings": word.get("meanings") or [],
                        "hsk_band": word.get("hsk_band"),
                    }
                )
                have.add(word["id"])
    known = await known_word_context(conn, user_id, topic=topic, limit=150)
    known_ids = await known_word_ids(conn, user_id)
    target_ids = {t["id"] for t in targets}

    style = normalize_style(character)
    current_band = max(1, estimate.level)
    current_coverage = next(
        (b.coverage for b in estimate.bands if b.band == current_band), 0.0
    )
    speak_only = estimate.only_chinese or estimate.level >= 1 and current_coverage >= 0.9
    ratio = target_ratio(
        estimate.level,
        float(style.get("switch_speed", 0.5)),
        level_coverage=current_coverage,
        speak_only_chinese=speak_only,
    )
    document = {
        "level": estimate.level,
        "ratio": ratio,
        "known": known,
        "targets": targets,
        "only_chinese": speak_only,
    }
    return PromptContext(
        estimate=estimate,
        document=document,
        known_ids=known_ids,
        target_ids=target_ids,
        ratio=ratio,
    )


async def prompt_materials(
    conn: AsyncConnection,
    user_id: str,
    embedder: Embedder,
    query_text: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    memories = await retrieve_memories(conn, user_id, embedder, query_text)
    mistakes = await active_mistakes(conn, user_id)
    return memories, mistakes
