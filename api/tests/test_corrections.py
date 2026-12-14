from __future__ import annotations

import pytest

from app.config import Settings
from app.schemas import ChatReply, Correction
from app.services.corrections import guard_corrections, quote_is_from_student
from app.services.llm import LLMClient
from app.services.prompts import build_system_prompt, mode_chat

SETTINGS = Settings()


def _prompt() -> str:
    return build_system_prompt(
        character={
            "name": "Laoshi",
            "personality": "Warm, patient and playful. Loves small jokes and celebrates effort.",
            "teaching_style": {
                "correction_strictness": "inline",
                "pace": 0.5,
                "switch_speed": 0.5,
            },
        },
        word_context={
            "level": 1,
            "ratio": 0.3,
            "known": [
                {"hanzi": "我", "pinyin": "wǒ", "meanings": ["I; me"], "hsk_band": 1},
                {"hanzi": "吃", "pinyin": "chī", "meanings": ["to eat"], "hsk_band": 1},
                {
                    "hanzi": "披萨",
                    "pinyin": "pīsà",
                    "meanings": ["pizza"],
                    "hsk_band": 2,
                },
            ],
            "targets": [],
            "only_chinese": False,
        },
        memories=[],
        mistakes=[],
        mode=mode_chat(topic="food", inline_corrections=True),
    )


def test_prompt_states_the_strict_correction_rules():
    text = _prompt()
    assert "Correct only clear errors" in text
    assert "wrong word" in text and "wrong word order" in text
    assert "wrong measure word" in text and "missing required particle" in text
    assert "Do not correct a grammatical sentence" in text
    assert "not a style preference" in text
    assert 'quote only words the student actually wrote' in text
    assert "Never add, remove, reorder, or replace words in the quote" in text


def test_prompt_has_both_required_correction_examples():
    text = _prompt()
    assert "Student: 我吃一半披萨。" in text
    assert "Student: 我买了一片的披萨。" in text
    assert "a grammatical sentence gets no correction" in text
    assert "a clear measure-word error is corrected" in text


def test_guard_keeps_quotes_the_student_actually_wrote():
    text = "我买了一片的披萨。"
    assert quote_is_from_student("一片的披萨", text) is True
    assert quote_is_from_student("一个披萨", text) is False

    kept = guard_corrections(
        [
            Correction(
                original="一片的披萨",
                corrected="一片披萨",
                category="measure_word",
                note="No 的.",
            )
        ],
        text,
    )
    assert kept[0]["original"] == "一片的披萨"


def test_guard_never_quotes_words_the_student_did_not_write():
    kept = guard_corrections(
        [
            Correction(
                original="我买了两个披萨",
                corrected="我买了一片披萨",
                category="measure_word",
                note="Use 一片.",
            )
        ],
        "我买了一片的披萨。",
    )
    assert kept and kept[0]["original"] == ""
    assert kept[0]["corrected"] == "我买了一片披萨"


def test_guard_drops_no_op_and_empty_corrections():
    kept = guard_corrections(
        [
            Correction(original="我吃一半披萨", corrected="我吃一半披萨", category="grammar"),
            Correction(original="", corrected="", category="grammar"),
        ],
        "我吃一半披萨",
    )
    assert kept == []


async def _ask_model(student_text: str) -> ChatReply:
    client = LLMClient(
        base_url=SETTINGS.deepseek_base_url,
        api_key=SETTINGS.deepseek_api_key,
        default_model=SETTINGS.deepseek_model,
        extra_body={"thinking": {"type": "disabled"}},
    )
    try:
        return await client.complete_json(
            [
                {"role": "system", "content": _prompt()},
                {"role": "user", "content": student_text},
            ],
            ChatReply,
            temperature=0.0,
            max_tokens=400,
        )
    finally:
        await client.aclose()


live = pytest.mark.skipif(
    not SETTINGS.deepseek_api_key, reason="DEEPSEEK_API_KEY is not configured"
)


@live
async def test_live_grammatical_input_gets_no_correction():
    reply = await _ask_model("我吃一半披萨")
    assert reply.corrections == [], reply.corrections


@live
async def test_live_clear_measure_word_error_gets_a_correction():
    reply = await _ask_model("一片的披萨")
    assert reply.corrections, "laoshi missed a clear measure-word error"
    assert any(c.category == "measure_word" for c in reply.corrections)
    for correction in reply.corrections:
        if correction.original:
            assert quote_is_from_student(correction.original, "一片的披萨")
