"""Deterministic exercises per skill. They need no AI, so they also work offline."""

from __future__ import annotations

import random
from typing import Any

from psycopg import AsyncConnection

from app.services.serializers import word_public

CHOICES = 4


def _gloss(word: dict[str, Any]) -> str:
    return "; ".join([m for m in word["meanings"] if m][:2])


def _options(answer: str, others: list[str], rng: random.Random) -> list[str]:
    distinct = [value for value in dict.fromkeys(others) if value and value != answer]
    options = [answer, *rng.sample(distinct, min(CHOICES - 1, len(distinct)))]
    rng.shuffle(options)
    return options


def build_exercise(
    skill: str, word: dict[str, Any], others: list[dict[str, Any]], rng: random.Random
) -> dict[str, Any]:
    """An exercise for one word. ``context`` falls back to production without an example."""
    base = {"skill": skill, "word": word, "word_id": word["id"]}
    hanzi = [other["hanzi"] for other in others if len(other["hanzi"]) == len(word["hanzi"])]
    if skill == "meaning":
        return {
            **base,
            "prompt": word["hanzi"],
            "answer": _gloss(word),
            "options": _options(_gloss(word), [_gloss(other) for other in others], rng),
        }
    if skill == "listening":
        return {**base, "answer": word["hanzi"], "options": _options(word["hanzi"], hanzi, rng)}
    example = word.get("example_zh") or ""
    if skill == "context" and word["hanzi"] in example:
        return {
            **base,
            "prompt": example.replace(word["hanzi"], "＿＿"),
            "hint": word.get("example_en") or "",
            "answer": word["hanzi"],
            "options": _options(word["hanzi"], hanzi, rng),
        }
    if skill == "pronunciation":
        return {**base, "prompt": word["hanzi"], "answer": word["pinyin"]}
    return {
        **base,
        "skill": "production",
        "prompt": _gloss(word),
        "hint": word["pinyin"],
        "answer": word["hanzi"],
    }


async def similar_words(
    conn: AsyncConnection, words: list[dict[str, Any]], limit: int = 40
) -> list[dict[str, Any]]:
    """Distractors from the same HSK bands."""
    bands = {word["hsk_band"] or 1 for word in words} or {1}
    cur = await conn.execute(
        "select * from public.words where hsk_band = any(%s) and not (id = any(%s)) "
        "order by random() limit %s",
        (list(bands), [word["id"] for word in words], limit),
    )
    return [word_public(row) for row in await cur.fetchall()]
