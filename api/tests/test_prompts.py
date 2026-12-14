from app.services.prompts import (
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
