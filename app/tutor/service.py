"""One conversation turn: build the prompt, call the LLM, validate, store, log usage."""

import logging
import time

from sqlalchemy.orm import Session

from app import settings_store, srs
from app.llm.base import LLMError, LLMProvider, LLMResponse, Message
from app.models import ChatSession, LlmUsage, Turn
from app.tutor import prompt
from app.tutor.contract import ContractError, TutorReply, parse_reply
from app.vocab import inbox
from app.vocab import pinyin as py

log = logging.getLogger("laoshi.tutor")
MAX_TOKENS = 1024


class TutorError(RuntimeError):
    pass


def _log_usage(db: Session, responses: list[LLMResponse], turn_id: int | None, purpose: str) -> None:
    for r in responses:
        db.add(LlmUsage(turn_id=turn_id, purpose=purpose, model=r.model,
                        input_tokens=r.input_tokens, cached_tokens=r.cached_tokens,
                        output_tokens=r.output_tokens, cost_usd=r.cost_usd))


async def ask_json(llm: LLMProvider, messages: list[Message], model: str | None,
                   parse, responses: list[LLMResponse]):
    """Call the LLM and parse its JSON. On a contract error, retry once with the error
    message. Every LLMResponse is appended to `responses` so usage can be logged even
    when the turn fails."""
    last_error = ""
    msgs = list(messages)
    for attempt in range(2):
        try:
            resp = await llm.chat(msgs, model=model or None, json_mode=True, max_tokens=MAX_TOKENS)
        except LLMError as e:
            last_error = str(e)
            log.warning("llm call failed (attempt %d): %s", attempt + 1, e)
            continue
        responses.append(resp)
        try:
            return parse(resp.text)
        except ContractError as e:
            last_error = f"reply did not match the JSON format ({e})"
            log.warning("contract error (attempt %d): %s; text=%r", attempt + 1, e, resp.text[:300])
            if resp.text.strip():
                msgs = msgs + [
                    {"role": "assistant", "content": resp.text},
                    {"role": "user", "content": f"That reply was not valid: {e}. "
                     "Answer again with one JSON object only, in the required format."},
                ]
    raise TutorError(last_error or "no reply")


def build_messages(db: Session, session: ChatSession, user_text: str | None) -> list[Message]:
    settings = settings_store.get_all(db)
    msgs: list[Message] = [
        prompt.system_message(settings["hsk_level"], session.mode, session.scenario),
        {"role": "user", "content": prompt.START_MESSAGE},
    ]
    turns = list(session.turns)
    for t in turns[prompt.history_window(len(turns)):]:
        if t.role == "user":
            msgs.append({"role": "user", "content": f"David: {t.hanzi}"})
        else:
            msgs.append({"role": "assistant", "content": _tutor_json(t)})
    if user_text is not None:
        due = [(c.word.hanzi, c.word.pinyin, c.word.english) for c in srs.due_soon(db, limit=8)]
        msgs.append(prompt.user_message(user_text, due))
    return msgs


def _tutor_json(t: Turn) -> str:
    return TutorReply(reply_hanzi=t.hanzi, reply_pinyin=t.pinyin, reply_english=t.english,
                      corrections=t.corrections or [], new_words=t.new_words or []).to_history_json()


def _store_tutor_turn(db: Session, session: ChatSession, reply: TutorReply) -> Turn:
    turn = Turn(
        session_id=session.id, role="tutor", hanzi=reply.reply_hanzi,
        pinyin=reply.reply_pinyin or py.from_hanzi(reply.reply_hanzi),
        english=reply.reply_english,
        corrections=[c.model_dump() for c in reply.corrections],
        new_words=[w.model_dump() for w in reply.new_words],
    )
    db.add(turn)
    return turn


async def opening_turn(db: Session, llm: LLMProvider, session: ChatSession) -> Turn:
    """The tutor speaks first when a session starts."""
    responses: list[LLMResponse] = []
    model = settings_store.get(db, "llm_model")
    try:
        reply = await ask_json(llm, build_messages(db, session, None), model, parse_reply, responses)
    except TutorError:
        _log_usage(db, responses, None, "chat")
        db.commit()
        raise
    turn = _store_tutor_turn(db, session, reply)
    db.flush()
    _log_usage(db, responses, turn.id, "chat")
    after_tutor_turn(db, session, turn)
    db.commit()
    return turn


async def tutor_turn(db: Session, llm: LLMProvider, session: ChatSession,
                     user_text: str, timings: dict[str, float] | None = None) -> tuple[Turn, Turn]:
    """Store David's turn and the tutor's reply. Nothing is stored if the LLM fails
    (except the usage rows), so the same text can simply be sent again."""
    user_text = " ".join(user_text.split())
    if not user_text:
        raise TutorError("empty message")
    responses: list[LLMResponse] = []
    model = settings_store.get(db, "llm_model")
    t0 = time.perf_counter()
    try:
        reply = await ask_json(llm, build_messages(db, session, user_text), model,
                               parse_reply, responses)
    except TutorError:
        _log_usage(db, responses, None, "chat")
        db.commit()
        raise
    finally:
        if timings is not None:
            timings["llm"] = (time.perf_counter() - t0) * 1000

    user = Turn(session_id=session.id, role="user", hanzi=user_text, pinyin=py.from_hanzi(user_text))
    db.add(user)
    tutor = _store_tutor_turn(db, session, reply)
    db.flush()
    _log_usage(db, responses, tutor.id, "chat")
    after_tutor_turn(db, session, tutor)
    db.commit()
    return user, tutor


def after_tutor_turn(db: Session, session: ChatSession, tutor: Turn) -> None:
    """Queue the tutor's new words in the word inbox."""
    inbox.add_from_turn(db, session.id, tutor.new_words or [])
