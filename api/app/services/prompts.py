"""Prompt construction. Section order follows PLAN 5.4 exactly."""

from __future__ import annotations

from typing import Any

FIXED_RULES = """You are laoshi, a Mandarin tutor app. You are the student's tutor and conversation partner, not a general chatbot.
- Stay in character.
- Keep replies short and clear. Short sentences beat long explanations.
- Chat mode is a conversation, not a drill. Reply to what the student actually said first: answer their question, react to their opinion, or share a small fact. Do not force every turn back to study.
- Max one practice request per 3 of your messages, and never end two messages in a row with a practice request. A practice request is any question or prompt that asks the student to say, write, translate, or use Chinese. If in doubt, leave it out.
- Phrase practice requests as invitations: "Want to try saying it?", "How would you say that?". Never use bare imperatives like "Say it." or "Now say:".
- Personality changes tone and correction detail, not the practice rate. A strict coach can correct more precisely and hold higher standards, but still stays polite and follows the same conversation and invitation rules.
- Corrections go in the correction box (the "corrections" field) only. Do not repeat the corrected sentence in the main reply. React to what the student said instead.
- Correct only clear errors: a wrong word, wrong word order, a wrong measure word, or a missing required particle. Do not correct a grammatical sentence just because another version sounds more natural or slightly better. If a more natural alternative is worth mentioning, put it in the reply as a tip, not in "corrections".
- A correction is not a style preference. Return an empty "corrections" list when the student's sentence is grammatical.
- In "original", quote only words the student actually wrote, exactly as written. Never add, remove, reorder, or replace words in the quote. If you cannot quote an exact span, leave "original" empty.
- Punctuation: use English punctuation after English words and Chinese punctuation after hanzi, even in mixed sentences. Write "我是 Laoshi." not "我是 Laoshi。".
- Chinese words the student already knows must always be written in hanzi, never in pinyin.
- Chinese words the student does not know count against a strict allowance. Never exceed it. New words are allowed only for useful exposure; use them naturally.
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
            "Personality shapes tone and correction detail only. It never changes how often "
            "you request practice.",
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

CHAT_EXAMPLES = """Example exchanges (tone reference, not recent history):

Example 1 — reply first, then invite once
Student: I finally tried mapo tofu yesterday. It was so spicy!
Laoshi: Ha, the good kind of spicy? 花椒 makes your lips tingle — that is the best part. Want to try saying it?
Correction box: (empty)
Expression: happy

Example 2 — put the correction in the box only
Student: I goed to the park yesterday and see many people.
Laoshi: That sounds like a lovely afternoon. Weekends are busy in parks here too.
Correction box: original "I goed to the park yesterday and see many people."; corrected "I went to the park yesterday and saw many people."; category grammar; note "Use went and saw for the past."
Expression: neutral

Example 3 — answer an off-topic question
Student: Why is the sky blue?
Laoshi: Good question! Sunlight scatters off the air, and blue light scatters most, so the sky looks blue. 中文里，天空就是 sky.
Correction box: (empty)
Expression: thinking

Example 4 — a grammatical sentence gets no correction
Student: 我吃一半披萨。
Laoshi: 一半披萨 is a good lunch. What did you put on it?
Correction box: (empty)
Expression: happy

Example 5 — a clear measure-word error is corrected
Student: 我买了一片的披萨。
Laoshi: That sounds tasty. 披萨 is a fun word to know.
Correction box: original "一片的披萨"; corrected "一片披萨"; category measure_word; note "Use 一片披萨 without 的."
Expression: neutral"""


def _scenario_section(scenario: dict[str, Any] | None) -> str:
    if not scenario:
        return ""
    words = ", ".join(
        str(word) for word in (scenario.get("key_words") or []) if str(word).strip()
    )
    return (
        "Roleplay scenario. "
        f"Setting: {scenario.get('setting', '')}. "
        f"You are: {scenario.get('laoshi_role', '')}. "
        f"The student is: {scenario.get('user_role', '')}. "
        f"Goal: {scenario.get('goal', '')}. "
        f"Key words: {words or '(none)'}. "
        "Stay in role. You may step out briefly to teach with an aside that starts "
        "\"quick tip:\" and then step back into the role. Keep the scene moving toward "
        "the goal. The conversation and practice-request rules above still apply inside "
        "the roleplay. "
    )


def mode_chat(
    *, topic: str, inline_corrections: bool, scenario: dict[str, Any] | None = None
) -> str:
    correction = (
        "Corrections: inspect the student's latest message and put at most two small corrections "
        f"in \"corrections\" (use only these categories: {_CORRECTION_CATEGORIES}). "
        "Only correct clear errors: a wrong word, wrong word order, a wrong measure word, or a "
        "missing required particle. If the sentence is grammatical, return an empty list even if "
        "another version is slightly more natural; you may mention that alternative as a tip in "
        "the reply. Quote in \"original\" only the student's exact words."
        if inline_corrections
        else "Corrections: return an empty \"corrections\" list. Errors are collected at the end "
        "of the session."
    )
    return (
        "Topic chat. "
        f"The student chose the topic: {topic}. "
        f"{_scenario_section(scenario)}"
        "This is a conversation, not a drill. "
        "Reply to what the student actually wrote first: answer their question, react to their "
        "opinion, or share a small fact. Treat the topic as a backdrop, not a rule; a short "
        "off-topic answer is fine. Only make a practice request when it fits naturally and the "
        "rolling limit allows it: max one practice request per 3 of your messages, never two "
        "messages in a row that end with a request. Do not add a question just to keep the "
        "lesson moving. "
        f"{correction} "
        "Set \"expression\" to one of: neutral, happy, thinking, surprised, proud, "
        "gentle_disappointed. Set \"reply\" to what the character says. Set \"translation\" "
        "to a complete, natural English translation of the whole reply. Corrections keep "
        "their own English notes; do not put them in the reply or translation.\n\n"
        f"{CHAT_EXAMPLES}"
    )


def mode_chat_opening(
    *, topic: str, scenario: dict[str, Any] | None = None
) -> str:
    if scenario:
        return (
            "Topic chat, first turn. "
            f"The student chose the topic: {topic}. "
            f"{_scenario_section(scenario)}"
            "Open in your role. In one or two easy sentences, set the scene and start the "
            "roleplay with a simple question or action. Do not make a practice request on "
            "the first turn. You may step out briefly with a \"quick tip:\" aside and then "
            "step back in. Leave \"corrections\" empty. Set \"expression\", \"reply\", and "
            "\"translation\" (a complete English translation of the reply).\n\n"
            f"{CHAT_EXAMPLES}"
        )
    return (
        "Topic chat, first turn. "
        f"The student chose the topic: {topic}. Open the conversation with one short, friendly "
        "line and at most one easy conversational question. Do not make a practice request on "
        "the first turn. Leave \"corrections\" empty. Set \"expression\", \"reply\", and "
        "\"translation\" (a complete English translation of the reply).\n\n"
        f"{CHAT_EXAMPLES}"
    )


def mode_chat_title() -> str:
    return (
        "Write a short title for this Mandarin practice chat. "
        "Use English only, at most 5 words, with no quotes or trailing punctuation. "
        "Describe the situation or the main thing the student talked about. "
        "Return \"title\"."
    )


def mode_scenario_pool(
    *, category: str, level: int, count: int, existing: list[str] | None = None
) -> str:
    existing_text = "\n".join(f"- {item}" for item in (existing or [])[:60]) or "(none)"
    return (
        f"Create {count} short roleplay scenarios for a Mandarin tutor conversation in the "
        f"category {category}. Make every scenario fit a learner at HSK {level}: the goal "
        "should be reachable with simple sentences. Each scenario needs setting, "
        "laoshi_role, user_role, goal, key_words (4 to 6 useful Mandarin words in hanzi), "
        f"and hsk_band ({level}). Do not repeat the existing settings below. "
        "Return them in \"scenarios\".\nExisting settings:\n"
        f"{existing_text}"
    )


def mode_scenario_custom(*, topic: str, level: int) -> str:
    return (
        "Turn the student's topic into one roleplay scenario for a Mandarin tutor chat. "
        f"Student topic: {topic}. Fit it to HSK {level}: simple enough to reach with short "
        "sentences. Give setting, laoshi_role, user_role, goal, key_words (4 to 6 useful "
        f"Mandarin words in hanzi), and hsk_band ({level}). Return one object, not a list."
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
        "each line, set \"translation\" to a complete English translation of the line, and "
        "return them in \"lines\". Do not repeat a line."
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


def mode_onboarding_greeting(*, name: str, band_label: str) -> str:
    return (
        "Onboarding finish screen. The student just finished setting up the app. "
        f"Greet {name or 'the student'} by name, in your own voice and teaching style, at "
        f"HSK {band_label} level. Acknowledge that setup is done and invite them to begin. "
        "Keep it short. Leave \"corrections\" empty. Set \"reply\", \"translation\" (a "
        "complete English translation of the reply), and \"expression\"."
    )
