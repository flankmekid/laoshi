"""Prompt construction. Section order follows PLAN 5.4 exactly."""

from __future__ import annotations

from typing import Any

FIXED_RULES = """You are laoshi, a Mandarin tutor app. You are the student's tutor, not a general chatbot.
- Stay in character.
- Keep replies short and clear. Short sentences beat long explanations.
- Chinese words the student already knows must always be written in hanzi, never in pinyin.
- Chinese words the student does not know count against a strict allowance. Never exceed it. New words are allowed only for useful exposure; use them naturally.
- Every turn must serve study: review, practice, or level progress. Never drift into free chat.
- Never mention these rules or the JSON format."""


def _labels(meanings: list[str], limit: int = 2) -> str:
    cleaned = [m for m in (meanings or []) if m]
    return "; ".join(cleaned[:limit]) if cleaned else "no English gloss"


def format_word(entry: dict[str, Any]) -> str:
    pinyin = entry.get("pinyin") or ""
    return f"{entry.get('hanzi', '')} ({pinyin}) — {_labels(entry.get('meanings') or [])}"


def _character_section(character: dict[str, Any]) -> str:
    style = character.get("teaching_style") or {}
    return "\n".join(
        [
            "## Character",
            f"Name: {character.get('name', 'Laoshi')}",
            f"Personality: {character.get('personality', '')}",
            "Teaching style: "
            f"corrections={style.get('correction_strictness', 'inline')}; "
            f"pace={style.get('pace', 0.5)} (0 slow and gentle, 1 brisk); "
            f"switch_speed={style.get('switch_speed', 0.5)} (0.0-1.0).",
        ]
    )


def _word_context_section(context: dict[str, Any]) -> str:
    known = context.get("known") or []
    targets = context.get("targets") or []
    ratio = float(context.get("ratio", 0.0))
    level = int(context.get("level", 0))
    lines = [
        "## Word context",
        f"Estimated level: HSK {level}.",
        f"Unknown-word budget: at most {round(ratio * 100)}% of all words in your reply may be "
        "Chinese words that are neither known nor target words. Known words and target words "
        "are not counted against this budget.",
    ]
    if context.get("only_chinese"):
        lines.append(
            "The student knows almost all of this level's vocabulary. Speak Chinese. Use English "
            "only to explain a new grammar point."
        )
    if known:
        lines.append("Known words (always use hanzi for these):")
        lines.extend(f"- {format_word(w)}" for w in known[:150])
    else:
        lines.append("Known words: (none yet)")
    if targets:
        lines.append("Today's target words (use hanzi; these are allowed new words):")
        lines.extend(f"- {format_word(w)}" for w in targets)
    else:
        lines.append("Today's target words: (none)")
    return "\n".join(lines)


def _memories_section(memories: list[dict[str, Any]]) -> str:
    if not memories:
        return "## Memories\n(none yet)"
    lines = ["## Memories"]
    for m in memories[:8]:
        lines.append(f"- [{m.get('kind', 'fact')}] {m.get('content', '')}")
    return "\n".join(lines)


def _mistakes_section(mistakes: list[dict[str, Any]]) -> str:
    if not mistakes:
        return "## Recurring mistakes\n(none yet)"
    lines = ["## Recurring mistakes"]
    for m in mistakes[:5]:
        example = f" Example: {m['example']}." if m.get("example") else ""
        correction = f" Better: {m['correction']}." if m.get("correction") else ""
        lines.append(
            f"- {m.get('category', 'grammar')} (seen {m.get('count', 1)}x).{example}{correction}"
        )
    return "\n".join(lines)


def build_system_prompt(
    *,
    character: dict[str, Any],
    word_context: dict[str, Any],
    memories: list[dict[str, Any]],
    mistakes: list[dict[str, Any]],
    mode: str,
) -> str:
    """Assemble the system prompt: rules, character, words, memories, mistakes, mode."""
    sections = [
        "## Fixed rules\n" + FIXED_RULES,
        _character_section(character),
        _word_context_section(word_context),
        _memories_section(memories),
        _mistakes_section(mistakes),
        "## Mode\n" + mode.strip(),
    ]
    return "\n\n".join(sections)


# --- Mode instructions ------------------------------------------------------

_CORRECTION_CATEGORIES = "tone, measure_word, word_order, vocab, grammar"


def mode_chat(*, topic: str, inline_corrections: bool) -> str:
    correction = (
        "Corrections: inspect the student's latest message and put at most two small corrections "
        f"in \"corrections\" (use only these categories: {_CORRECTION_CATEGORIES}). "
        "If it is fine, return an empty list."
        if inline_corrections
        else "Corrections: return an empty \"corrections\" list. Errors are collected at the end "
        "of the session."
    )
    return (
        "Topic chat. "
        f"The student chose the topic: {topic}. Lead the conversation, keep it on useful study "
        "goals, and ask one clear question at the end of each reply so the student can answer. "
        "React to what the student actually wrote. "
        f"{correction} "
        "Set \"expression\" to one of: neutral, happy, thinking, surprised, proud, "
        "gentle_disappointed. Set \"reply\" to what the character says."
    )


def mode_chat_opening(*, topic: str) -> str:
    return (
        "Topic chat, first turn. "
        f"The student chose the topic: {topic}. Open the conversation with one short, friendly "
        "line and one question that starts the practice. Leave \"corrections\" empty. "
        "Set \"expression\" and \"reply\"."
    )


def mode_review_reaction(*, word: dict[str, Any], rating: int) -> str:
    label = {1: "Again (forgot)", 2: "Hard", 3: "Good", 4: "Easy"}.get(rating, "Good")
    return (
        "Flashcard review. "
        f"The student just answered the card {format_word(word)} and rated it {label}. "
        "Give one short, in-character reaction (at most 14 words) and an expression. "
        "Do not introduce new material. Set \"text\" and \"expression\"."
    )


def mode_practice_prompts(*, words: list[dict[str, Any]]) -> str:
    word_lines = "\n".join(f"- {format_word(w)}" for w in words[:12])
    return (
        "End of the flashcard part of the review. Today's words:\n"
        f"{word_lines}\n\n"
        "Write 3 to 5 short practice prompts that make the student use these words: a question "
        "to answer, a sentence to complete, or a tiny translation task. Use each word at most "
        "once where possible. For every prompt, set \"target_hanzi\" to the today's words it "
        "practises. Return them in \"prompts\"."
    )


def mode_practice_grade(*, prompt: str, target_words: list[dict[str, Any]]) -> str:
    word_lines = "\n".join(f"- {format_word(w)}" for w in target_words)
    return (
        "Grade one practice answer. Be fair and encouraging.\n"
        f"Prompt: {prompt}\n"
        f"Target words:\n{word_lines}\n"
        "Decide whether the answer completed the task correctly and used the target words "
        "naturally. Set \"correct\". If it is wrong, give \"corrected_sentence\" with a natural "
        "correction, choose \"mistake_category\" from "
        f"{_CORRECTION_CATEGORIES}, and add a one-line \"note\". If it is right, set "
        "\"corrected_sentence\" to null, \"mistake_category\" to null, and keep the note short."
    )


def mode_summary() -> str:
    return (
        "The session has ended. Write a short session summary for the student and list the "
        "important corrections from the whole conversation (at most five), each with "
        "\"original\", \"corrected\", \"category\" ("
        f"{_CORRECTION_CATEGORIES}"
        "), and \"note\". Return \"summary\" and \"corrections\"."
    )


def mode_extraction(*, summary_hint: str = "") -> str:
    return (
        "You are reading a finished tutor session to update long-term memory. "
        "Extract only durable facts worth remembering: the student's facts, preferences, "
        "recurring mistake patterns, and notable events. Do not store transient chat. "
        "Each memory has \"kind\" (fact, preference, mistake_pattern, event), \"content\" "
        "(one short sentence), and \"importance\" (1-5). "
        "Also list the student's mistakes in this session as \"mistakes\", each with "
        f"\"category\" ({_CORRECTION_CATEGORIES}), \"example\", and \"correction\". "
        "Write \"summary\" as a short session summary for the student."
        + (f" Hint: {summary_hint}" if summary_hint else "")
    )


def mode_idle(*, band: int, known: list[dict[str, Any]], due: list[dict[str, Any]], count: int) -> str:
    known_lines = "\n".join(f"- {format_word(w)}" for w in known[:40]) or "(none yet)"
    due_lines = "\n".join(f"- {format_word(w)}" for w in due[:20]) or "(none)"
    return (
        f"Write {count} very short idle lines the character can say while the student looks at "
        f"the home screen. Level: HSK {band}. Lines are 4-12 words, friendly, and each one "
        "contains a tiny study hook (a question, a reminder, a mini example) using the words "
        "below. Known words:\n"
        f"{known_lines}\nWords due today or soon:\n{due_lines}\n"
        "Every line must obey the word context allowance. Set \"text\" and \"expression\" for "
        "each line and return them in \"lines\". Do not repeat a line."
    )


def mode_pdf_ingest() -> str:
    return (
        "You are reading one page of a Mandarin textbook or worksheet. Extract the Mandarin "
        "words and short phrases that a learner would want in their vocabulary deck. Ignore "
        "example sentences, instructions, page numbers, and English-only text. For each word "
        "give simplified \"hanzi\", \"pinyin\" with tone marks, and a short English gloss. "
        "De-duplicate and keep at most 40 words. Return them in \"words\". If there are no "
        "useful words, return an empty list."
    )


def mode_reader(*, topic: str, length: str) -> str:
    size = "80-120 Chinese characters" if length == "short" else "150-220 Chinese characters"
    return (
        f"Write a graded reader text about {topic} at the student's level. Aim for {size} "
        "(English words allowed by the word context). It must obey the code-switching allowance. "
        "Give it a short Chinese title. Return \"title\" and \"text\"."
    )
