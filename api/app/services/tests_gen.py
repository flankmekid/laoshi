"""Generate band tests from the database and grade them exactly (PLAN 5.7).

Nothing here calls an LLM. Word-order sentences come from the HSK 3.0 seed data
(example_zh), which is a fixed source under CC BY 4.0.
"""

from __future__ import annotations

import random
import re
from typing import Any, Callable

import jieba

from app.services.tokenize import CJK

PASS_PERCENT = 80.0
BAND_TEST_ITEMS = 20

_WORD_CHAR = re.compile(r"[\w]")


def sentence_tokens(text: str) -> list[str]:
    """jieba pieces with punctuation dropped."""
    return [
        piece
        for piece in jieba.lcut(text or "")
        if piece.strip() and _WORD_CHAR.search(piece)
    ]


def _primary_meaning(word: dict[str, Any]) -> str:
    meanings = [str(m).strip() for m in (word.get("meanings") or []) if str(m).strip()]
    return meanings[0] if meanings else ""


def _hsk_label(band: int | None) -> str:
    return "7-9" if band == 7 else str(band or "")


def _distractors(
    target: dict[str, Any],
    pool: list[dict[str, Any]],
    extract: Callable[[dict[str, Any]], str],
    rng: random.Random,
    count: int = 3,
) -> list[str]:
    correct = extract(target)
    unique: list[str] = []
    seen: set[str] = {correct}
    for word in pool:
        if word["id"] == target["id"]:
            continue
        value = extract(word)
        if not value or value in seen:
            continue
        seen.add(value)
        unique.append(value)
    rng.shuffle(unique)
    return unique[:count]


def make_meaning_item(
    index: int, target: dict[str, Any], pool: list[dict[str, Any]], rng: random.Random
) -> dict[str, Any] | None:
    correct = _primary_meaning(target)
    distractors = _distractors(target, pool, _primary_meaning, rng)
    if not correct or len(distractors) < 3:
        return None
    choices = [correct, *distractors]
    rng.shuffle(choices)
    return {
        "index": index,
        "type": "meaning",
        "word_id": target["id"],
        "prompt": target["hanzi"],
        "choices": choices,
        "answer_index": choices.index(correct),
    }


def make_reading_item(
    index: int, target: dict[str, Any], pool: list[dict[str, Any]], rng: random.Random
) -> dict[str, Any] | None:
    correct = (target.get("pinyin") or "").strip()
    distractors = _distractors(target, pool, lambda w: (w.get("pinyin") or "").strip(), rng)
    if not correct or len(distractors) < 3:
        return None
    choices = [correct, *distractors]
    rng.shuffle(choices)
    return {
        "index": index,
        "type": "reading",
        "word_id": target["id"],
        "prompt": target["hanzi"],
        "choices": choices,
        "answer_index": choices.index(correct),
    }


def make_listening_item(
    index: int, target: dict[str, Any], pool: list[dict[str, Any]], rng: random.Random
) -> dict[str, Any] | None:
    correct = target["hanzi"]
    distractors = _distractors(target, pool, lambda w: w["hanzi"], rng)
    if len(distractors) < 3:
        return None
    choices = [correct, *distractors]
    rng.shuffle(choices)
    return {
        "index": index,
        "type": "listening",
        "word_id": target["id"],
        "prompt": "Listen and choose the word you hear.",
        "choices": choices,
        "answer_index": choices.index(correct),
        "audio_url": None,
    }


def make_word_order_item(
    index: int, target: dict[str, Any], rng: random.Random
) -> dict[str, Any] | None:
    example = (target.get("example_zh") or "").strip()
    hanzi = target.get("hanzi") or ""
    if not example or not hanzi or hanzi not in example:
        return None
    tokens = sentence_tokens(example)
    if not (3 <= len(tokens) <= 9):
        return None
    expected = "".join(tokens)
    shuffled = list(tokens)
    for _ in range(8):
        rng.shuffle(shuffled)
        if shuffled != tokens:
            break
    return {
        "index": index,
        "type": "word_order",
        "word_id": target["id"],
        "prompt": target.get("example_en") or "Put the words in the right order.",
        "tokens": shuffled,
        "answer_text": expected,
    }


def _plan(listening: bool) -> list[str]:
    if listening:
        plan = ["meaning"] * 6 + ["reading"] * 6 + ["listening"] * 4 + ["word_order"] * 4
    else:
        plan = ["meaning"] * 8 + ["reading"] * 8 + ["word_order"] * 4
    return plan


def build_band_test(
    words: list[dict[str, Any]],
    *,
    rng: random.Random | None = None,
    listening: bool = False,
) -> list[dict[str, Any]]:
    rng = rng or random.Random()
    pool = list(words)
    if len(pool) < 4:
        raise ValueError("not enough words in this band")
    plan = _plan(listening)
    rng.shuffle(plan)

    builders: dict[str, Callable[[int, dict[str, Any]], dict[str, Any] | None]] = {
        "meaning": lambda i, target: make_meaning_item(i, target, pool, rng),
        "reading": lambda i, target: make_reading_item(i, target, pool, rng),
        "listening": lambda i, target: make_listening_item(i, target, pool, rng),
        "word_order": lambda i, target: make_word_order_item(i, target, rng),
    }
    order = list(pool)
    rng.shuffle(order)

    used: set[Any] = set()
    items: list[dict[str, Any]] = []
    for index, kind in enumerate(plan):
        builder = builders[kind]
        made = None
        for target in order:
            if target["id"] in used:
                continue
            made = builder(index, target)
            if made is not None:
                used.add(target["id"])
                break
        if made is None:
            raise ValueError(f"not enough words to build a {kind} item")
        items.append(made)
    return items


def public_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Items without anything that gives away the answer."""
    return [
        {key: value for key, value in item.items() if key not in {"answer_index", "answer_text", "word_id"}}
        for item in items
    ]


def expected_text(item: dict[str, Any]) -> str:
    if item["type"] == "word_order":
        return item["answer_text"]
    return item["choices"][item["answer_index"]]


def _normalize_answer(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or ""))


def item_is_correct(item: dict[str, Any], answer: Any) -> bool:
    if item["type"] == "word_order":
        return isinstance(answer, str) and _normalize_answer(answer) == _normalize_answer(
            item["answer_text"]
        )
    return isinstance(answer, int) and not isinstance(answer, bool) and answer == item.get(
        "answer_index"
    )


def grade_test(items: list[dict[str, Any]], answers: list[Any]) -> dict[str, Any]:
    results = []
    correct_count = 0
    for item in items:
        index = item["index"]
        answer = answers[index] if index < len(answers) else None
        correct = item_is_correct(item, answer)
        correct_count += int(correct)
        results.append(
            {
                "index": index,
                "type": item["type"],
                "word_id": item.get("word_id"),
                "correct": correct,
                "answer": answer,
                "expected": expected_text(item),
            }
        )
    total = len(items)
    score = round(100.0 * correct_count / total, 2) if total else 0.0
    return {
        "score": score,
        "passed": bool(total and score >= PASS_PERCENT - 1e-9),
        "correct": correct_count,
        "total": total,
        "items": results,
    }
