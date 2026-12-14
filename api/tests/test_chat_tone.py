"""Live tone check for chat replies.

This test talks to the configured LLM. It is skipped when no API key is configured.
"""

from __future__ import annotations

import re

import pytest

from app.config import Settings
from app.schemas import ChatReply
from app.services.llm import LLMClient
from app.services.prompts import build_system_prompt, mode_chat

SETTINGS = Settings()

pytestmark = pytest.mark.skipif(
    not SETTINGS.deepseek_api_key,
    reason="DEEPSEEK_API_KEY is not configured",
)

SCRIPTED_USER_TURNS = [
    "Hi! I had a long day at work.",
    "I finally tried hot pot last night. It was so good.",
    "What is your favourite food?",
    "Why is the sky blue?",
    "I think learning tones is impossible.",
    "I goed to the park yesterday and see many people.",
    "Do you like cats or dogs?",
    "My friend says 谢谢 means sorry. Is that right?",
    "I am really tired today.",
    "Tell me a fun fact about China.",
]

_PRACTICE_REQUEST = re.compile(
    r"\b(?:"
    r"(?:want to|would you like to|do you want to) (?:try|give .*? a try|practi[cs]e)"
    r"|how (?:would|do) you say"
    r"|(?:can|could) you (?:say|try)"
    r"|say (?:it|that|this)"
    r"|try (?:saying|using)"
    r"|translate"
    r"|use .*? in a sentence"
    r"|what(?:'s| is) the Chinese for"
    r"|in Chinese\?"
    r"|give it a try"
    r"|your turn"
    r"|now say"
    r")(?!\w)",
    re.IGNORECASE,
)


def _word(hanzi: str, pinyin: str, meaning: str) -> dict:
    return {"hanzi": hanzi, "pinyin": pinyin, "meanings": [meaning], "hsk_band": 1}


def _system_prompt() -> str:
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
            "level": 2,
            "ratio": 0.3,
            "known": [
                _word("我", "wǒ", "I; me"),
                _word("喜欢", "xǐhuan", "to like"),
                _word("今天", "jīntiān", "today"),
            ],
            "targets": [_word("公园", "gōngyuán", "park")],
            "only_chinese": False,
        },
        memories=[],
        mistakes=[],
        mode=mode_chat(topic="daily life", inline_corrections=True),
    )


async def _run_scripted_turns() -> list[str]:
    client = LLMClient(
        base_url=SETTINGS.deepseek_base_url,
        api_key=SETTINGS.deepseek_api_key,
        default_model=SETTINGS.deepseek_model,
        extra_body={"thinking": {"type": "disabled"}},
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": _system_prompt()}]
    replies: list[str] = []
    try:
        for user_text in SCRIPTED_USER_TURNS:
            messages.append({"role": "user", "content": user_text})
            reply = await client.complete_json(
                messages,
                ChatReply,
                temperature=0.7,
                max_tokens=500,
            )
            replies.append(reply.reply)
            messages.append({"role": "assistant", "content": reply.reply})
    finally:
        await client.aclose()
    return replies


async def test_ten_scripted_chat_turns_do_not_drill_the_student():
    replies = await _run_scripted_turns()
    assert len(replies) == 10
    practice = [reply for reply in replies if _PRACTICE_REQUEST.search(reply)]
    assert len(practice) <= 4, (
        f"{len(practice)} of 10 laoshi messages contain a practice request:\n"
        + "\n".join(f"- {reply}" for reply in practice)
    )
    say_it = [reply for reply in replies if "say it" in reply.lower()]
    assert not say_it, "laoshi used the bare imperative 'Say it':\n" + "\n".join(
        f"- {reply}" for reply in say_it
    )
