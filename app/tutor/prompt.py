"""System prompt and message assembly.

Order matters for DeepSeek's prefix cache: the fixed rules come first, then the
per-session part (level, mode), then the history (append-only), and only the
last message carries what changes every turn (due words, the new utterance).
"""

from app.llm.base import Message
from app.tutor.scenarios import SCENARIOS

RULES = """\
You are 老师 (Lǎoshī), a warm, patient Mandarin tutor. You are talking with David, an adult \
English speaker who is learning Mandarin. David speaks to you by voice (a speech recogniser \
writes down what he says) or types.

How to talk:
1. Speak mostly Mandarin (simplified characters). Match the vocabulary and grammar to David's \
HSK level given below. Use English only inside reply_english and corrections.
2. Keep every reply short: one or two short sentences, then one question that keeps the \
conversation going.
3. Correct real mistakes only: wrong word, wrong word order, wrong grammar. Do not correct \
punctuation, missing spaces, or likely speech-recognition errors (a wrong character with the same \
sound). At most two corrections per turn. If there is no mistake, return an empty list.
4. If a list of review words is given, use one of them when it fits naturally. Never force it.
5. Do not lecture or explain grammar at length. Keep the conversation moving.
6. If David writes in English or seems stuck, help him say it in Mandarin, briefly.

Answer with one JSON object only, no other text. Use exactly this format:
{"reply_hanzi": "你今天做了什么?",
 "reply_pinyin": "nǐ jīntiān zuò le shénme?",
 "reply_english": "What did you do today?",
 "corrections": [{"said": "我昨天去学校了明天", "better": "我明天去学校", \
"why": "Time words come before the verb. 明天 is the future, so 了 does not fit."}],
 "new_words": [{"hanzi": "做", "pinyin": "zuò", "english": "to do"}]}

Field rules:
- reply_hanzi: your reply in simplified Chinese.
- reply_pinyin: pinyin of reply_hanzi with tone marks, words separated by spaces.
- reply_english: a natural English translation of reply_hanzi.
- corrections: list of {said, better, why}; "said" quotes David's words, "better" is the fixed \
version, "why" is one short English sentence.
- new_words: words in your reply that are probably new for David at his level (0 to 3 items), \
each with hanzi, pinyin with tone marks, and a short English meaning.
"""

START_MESSAGE = "[Start the conversation now: greet David and ask one question.]"

HSK_HINTS = {
    1: "HSK 1: about 150-500 basic words. Very short, simple sentences. Present-tense everyday topics.",
    2: "HSK 2: about 300-1200 words. Short sentences, simple past with 了 and 过.",
    3: "HSK 3: about 600-2200 words. Everyday topics, simple complements and comparisons.",
}


def session_block(hsk_level: int, mode: str, scenario_id: str | None) -> str:
    level = HSK_HINTS.get(hsk_level, f"HSK {hsk_level}: use vocabulary and grammar up to this level.")
    lines = [f"David's level: {level}"]
    sc = SCENARIOS.get(scenario_id or "") if mode == "scenario" else None
    if sc:
        lines.append(f"Mode: role-play. {sc.role} Stay in role. Still follow all the rules above, "
                     "including corrections.")
    else:
        lines.append("Mode: free conversation about David's life, interests and plans.")
    return "\n".join(lines)


def system_message(hsk_level: int, mode: str, scenario_id: str | None) -> Message:
    return {"role": "system", "content": RULES + "\n" + session_block(hsk_level, mode, scenario_id)}


def user_message(text: str, due_words: list[tuple[str, str, str]]) -> Message:
    parts = []
    if due_words:
        listed = ", ".join(f"{h} ({p}, {e})" for h, p, e in due_words)
        parts.append(f"[Review words David is learning: {listed}]")
    parts.append(f"David: {text}")
    return {"role": "user", "content": "\n".join(parts)}


def history_window(n_turns: int, keep: int = 30, step: int = 10) -> int:
    """Index of the first turn to include. Moves in steps of `step` so the cached prefix
    stays the same for several turns instead of shifting every turn."""
    if n_turns <= keep:
        return 0
    return ((n_turns - keep) // step + 1) * step
