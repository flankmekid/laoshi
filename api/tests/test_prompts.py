from app.services.prompts import (
    CHAT_EXAMPLES,
    build_system_prompt,
    format_word,
    mode_chat,
    mode_idle,
    mode_practice_prompts,
    mode_review_reaction,
)


def word(hanzi, meanings):
    return {"hanzi": hanzi, "pinyin": "x", "meanings": meanings, "hsk_band": 1}


def prompt(**overrides):
    character = {
        "name": "Mei",
        "personality": "Kind and funny.",
        "teaching_style": {"correction_strictness": "inline", "pace": 0.5, "switch_speed": 0.4},
    }
    word_context = {
        "level": 2,
        "ratio": 0.3,
        "known": [word("你好", ["hello"])],
        "targets": [word("朋友", ["friend"])],
        "only_chinese": False,
    }
    values = {
        "character": character,
        "word_context": word_context,
        "memories": [{"kind": "fact", "content": "Likes hiking"}],
        "mistakes": [{"category": "tone", "example": "mā", "correction": "mǎ", "count": 2}],
        "mode": "Do the thing.",
    }
    values.update(overrides)
    return build_system_prompt(**values)


def test_sections_appear_in_the_planned_order():
    text = prompt()
    headings = [
        "## Fixed rules",
        "## Character",
        "## Word context",
        "## Memories",
        "## Recurring mistakes",
        "## Mode",
    ]
    positions = [text.index(h) for h in headings]
    assert positions == sorted(positions)


def test_word_context_contains_known_targets_and_budget():
    text = prompt()
    assert "你好 (x) — hello" in text
    assert "朋友 (x) — friend" in text
    assert "30%" in text
    assert "HSK 2" in text
    assert "never exceed" not in text.lower() or "Never exceed it" in text


def test_sections_are_capped():
    many_words = [word(f"词{i}", ["m"]) for i in range(160)]
    many_memories = [{"kind": "fact", "content": f"memory {i}"} for i in range(12)]
    many_mistakes = [
        {"category": "grammar", "example": f"e{i}", "correction": f"c{i}", "count": 1}
        for i in range(9)
    ]
    text = prompt(
        word_context={
            "level": 1,
            "ratio": 0.2,
            "known": many_words,
            "targets": [],
            "only_chinese": False,
        },
        memories=many_memories,
        mistakes=many_mistakes,
    )
    assert "词149" in text or "词150" not in text
    assert "词150" not in text
    assert "memory 7" in text and "memory 8" not in text
    assert "e4" in text and "e5" not in text


def test_modes_mention_the_right_contract_fields():
    chat = mode_chat(topic="food", inline_corrections=True)
    assert "food" in chat and "corrections" in chat and "expression" in chat
    reaction = mode_review_reaction(word=word("你好", ["hello"]), rating=1)
    assert "Again" in reaction and "text" in reaction
    practice = mode_practice_prompts(words=[word("你好", ["hello"])])
    assert "target_hanzi" in practice and "你好" in practice
    idle = mode_idle(band=1, known=[], due=[], count=6)
    assert "6" in idle and "lines" in idle
    assert format_word(word("你好", ["hello", "hi"])) == "你好 (x) — hello; hi"


def test_chat_rules_preserve_conversation_and_limit_practice_requests():
    text = prompt(mode=mode_chat(topic="food", inline_corrections=True))
    assert "Chat mode is a conversation, not a drill." in text
    assert "Max one practice request per 3 of your messages" in text
    assert "never end two messages in a row with a practice request" in text
    assert 'Want to try saying it?"' in text
    assert 'How would you say that?"' in text
    assert 'Never use bare imperatives like "Say it." or "Now say:"' in text
    assert 'Corrections go in the correction box (the "corrections" field) only' in text
    assert "Do not repeat the corrected sentence in the main reply" in text
    assert 'Write "我是 Laoshi." not "我是 Laoshi。"' in text
    assert "Personality changes tone and correction detail, not the practice rate" in text
    assert "ask one clear question at the end of each reply" not in text


def test_chat_prompt_has_examples_including_an_off_topic_answer():
    assert CHAT_EXAMPLES.count("\nStudent: ") == 5
    assert "Example 1" in CHAT_EXAMPLES
    assert "Example 2" in CHAT_EXAMPLES
    assert "Example 3" in CHAT_EXAMPLES
    assert "Example 4" in CHAT_EXAMPLES
    assert "Example 5" in CHAT_EXAMPLES
    assert "off-topic question" in CHAT_EXAMPLES
    assert "Correction box:" in CHAT_EXAMPLES
    assert "我吃一半披萨" in CHAT_EXAMPLES
    assert "一片的披萨" in CHAT_EXAMPLES
    assert "a grammatical sentence gets no correction" in CHAT_EXAMPLES
    assert "a clear measure-word error is corrected" in CHAT_EXAMPLES
    assert "Say it" not in CHAT_EXAMPLES
    assert "Now say" not in CHAT_EXAMPLES
    chat = mode_chat(topic="food", inline_corrections=True)
    assert CHAT_EXAMPLES in chat
