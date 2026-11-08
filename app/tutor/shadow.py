"""Shadowing: the app says a sentence, David repeats it, and the transcript is compared
with the target character by character.

Known limit: the speech recogniser tends to "hear" the right word even when the
pronunciation is off, so a perfect match is not a pronunciation grade.
"""

import difflib
import json
import random
import re

from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import settings_store, srs
from app.llm.base import LLMProvider, LLMResponse
from app.models import ChatSession, Turn
from app.tutor.contract import ContractError
from app.tutor.service import TutorError, _log_usage, ask_json
from app.vocab import pinyin as py

_HAN = re.compile(r"[㐀-鿿豈-﫿]")

SHADOW_RULES = """\
You write one sentence for a Mandarin shadowing exercise: the learner hears it and repeats it.
Rules: one natural, everyday sentence in simplified Chinese, 5 to 16 characters, at the \
learner's HSK level. Prefer the review words if given (use one when it fits). Vary topics and \
sentence patterns, and do not repeat the recent sentences.
Answer with one JSON object only, in this format:
{"hanzi": "我每天早上喝一杯茶。", "pinyin": "wǒ měitiān zǎoshang hē yì bēi chá.", \
"english": "I drink a cup of tea every morning."}
"""

FALLBACK_SENTENCES = [
    ("你好,我叫大卫。", "nǐ hǎo, wǒ jiào Dàwèi.", "Hello, my name is David."),
    ("我很喜欢喝茶。", "wǒ hěn xǐhuan hē chá.", "I really like drinking tea."),
    ("今天天气很好。", "jīntiān tiānqì hěn hǎo.", "The weather is nice today."),
    ("你想吃什么?", "nǐ xiǎng chī shénme?", "What do you want to eat?"),
    ("我明天去学校。", "wǒ míngtiān qù xuéxiào.", "I am going to school tomorrow."),
    ("这个多少钱?", "zhège duōshao qián?", "How much is this?"),
    ("我在学中文。", "wǒ zài xué Zhōngwén.", "I am learning Chinese."),
    ("请再说一遍。", "qǐng zài shuō yí biàn.", "Please say it again."),
]


class ShadowSentence(BaseModel):
    hanzi: str = Field(min_length=1, max_length=40)
    pinyin: str = ""
    english: str = ""

    @field_validator("hanzi")
    @classmethod
    def _chinese(cls, v: str) -> str:
        v = v.strip()
        if len(_HAN.findall(v)) < 2:
            raise ValueError("hanzi must be a Chinese sentence")
        return v


def parse_sentence(text: str) -> ShadowSentence:
    raw = (text or "").strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        raise ContractError("no JSON object found")
    try:
        return ShadowSentence.model_validate(json.loads(raw[start:end + 1]))
    except (json.JSONDecodeError, ValidationError) as e:
        raise ContractError(str(e).splitlines()[0]) from e


def current_session(db: Session) -> ChatSession:
    s = db.scalars(select(ChatSession).where(ChatSession.mode == "shadowing",
                                             ChatSession.ended_at.is_(None))
                   .order_by(ChatSession.id.desc())).first()
    if s is None:
        s = ChatSession(mode="shadowing")
        db.add(s)
        db.commit()
    return s


def latest_target(db: Session, session: ChatSession) -> Turn | None:
    return db.scalars(select(Turn).where(Turn.session_id == session.id, Turn.role == "tutor")
                      .order_by(Turn.id.desc())).first()


async def new_sentence(db: Session, llm: LLMProvider, session: ChatSession) -> tuple[Turn, bool]:
    """Store and return a new target sentence. Second value is True if the LLM made it,
    False if a fallback sentence was used because the LLM failed."""
    settings = settings_store.get_all(db)
    recent = [t.hanzi for t in db.scalars(select(Turn).where(Turn.session_id == session.id,
                                                             Turn.role == "tutor")
                                          .order_by(Turn.id.desc()).limit(8))]
    due = [f"{c.word.hanzi} ({c.word.english})" for c in srs.due_soon(db, limit=6)]
    user = [f"Learner level: HSK {settings['hsk_level']}."]
    if due:
        user.append("Review words: " + ", ".join(due))
    if recent:
        user.append("Recent sentences (do not repeat): " + " / ".join(recent))
    messages = [{"role": "system", "content": SHADOW_RULES},
                {"role": "user", "content": "\n".join(user)}]

    responses: list[LLMResponse] = []
    from_llm = True
    try:
        s = await ask_json(llm, messages, settings["llm_model"], parse_sentence, responses)
        hanzi, pinyin, english = s.hanzi, s.pinyin or py.from_hanzi(s.hanzi), s.english
    except TutorError:
        from_llm = False
        hanzi, pinyin, english = _fallback(db, recent)
    turn = Turn(session_id=session.id, role="tutor", hanzi=hanzi, pinyin=pinyin, english=english)
    db.add(turn)
    db.flush()
    _log_usage(db, responses, turn.id if from_llm else None, "shadow")
    db.commit()
    return turn, from_llm


def _fallback(db: Session, recent: list[str]) -> tuple[str, str, str]:
    """A short sentence the tutor said in a past conversation, or a built-in one."""
    past = [t for t in db.scalars(
        select(Turn).join(ChatSession).where(Turn.role == "tutor", ChatSession.mode != "shadowing")
        .order_by(Turn.id.desc()).limit(200))
        if 4 <= len(_HAN.findall(t.hanzi)) <= 20 and t.hanzi not in recent]
    if past:
        t = random.choice(past)
        return t.hanzi, t.pinyin, t.english
    choices = [s for s in FALLBACK_SENTENCES if s[0] not in recent] or FALLBACK_SENTENCES
    return random.choice(choices)


# --- comparison ---

_DIGITS = "零一二三四五六七八九"


def _int_to_hanzi(n: int) -> str:
    if n < 10:
        return _DIGITS[n]
    if n < 100:
        tens, ones = divmod(n, 10)
        return ("" if tens == 1 else _DIGITS[tens]) + "十" + (_DIGITS[ones] if ones else "")
    return "".join(_DIGITS[int(d)] for d in str(n))  # read digit by digit (years, numbers)


def normalize_for_compare(text: str) -> str:
    """Hanzi only. The recogniser writes numbers as digits (3个); turn them back (三个)."""
    text = re.sub(r"\d+", lambda m: _int_to_hanzi(int(m.group())), text)
    return "".join(_HAN.findall(text))


def compare(target: str, said: str) -> dict:
    t, s = normalize_for_compare(target), normalize_for_compare(said)
    marks = [{"ch": ch, "py": p, "ok": False} for ch, p in zip(t, _char_pinyin(t), strict=True)]
    extra: list[str] = []
    sm = difflib.SequenceMatcher(a=t, b=s, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for i in range(i1, i2):
                marks[i]["ok"] = True
        elif op in ("insert", "replace"):
            extra.append(s[j1:j2])
    matched = sum(m["ok"] for m in marks)
    score = round(100 * matched / len(t)) if t else 0
    return {"marks": marks, "extra": [e for e in extra if e], "score": score,
            "said": said, "perfect": bool(t) and matched == len(t) and not extra}


def _char_pinyin(chars: str) -> list[str]:
    from pypinyin import Style, pinyin

    # Per-character pinyin, but computed on the whole string so phrase readings are used.
    return [p[0] for p in pinyin(chars, style=Style.TONE, errors=lambda x: [""] * len(x))]
