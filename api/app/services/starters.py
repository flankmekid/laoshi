"""Short openings for free chats. Only authored material is cached on-device."""

from __future__ import annotations

import asyncio
import json
import random
import re
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field

from app.services.llm import LLMError
from app.services.store import get_profile, settings_from_profile
from app.services.usage import BudgetExceeded, PriceUnknown, purpose

CATALOG = json.loads((Path(__file__).parents[1] / "content/starters.json").read_text("utf8"))
TOPICS = {topic["subject"]: topic for topic in CATALOG}
AUTHORED = {item["id"]: item for topic in CATALOG for item in topic["starts"]}


class Question(BaseModel):
    subject: str = Field(max_length=32)
    zh: str = Field(min_length=3, max_length=65)
    en: str = Field(min_length=3, max_length=125)
    reply: str = Field(min_length=1, max_length=50)


class Questions(BaseModel):
    items: list[Question] = Field(max_length=6)


@dataclass
class Batch:
    revision: tuple
    expires: float
    items: list[dict]


# Bounded, process-local, and private. A restart can only cost a refresh.
_batches: OrderedDict[str, Batch] = OrderedDict()
_pending: set[str] = set()


def cached(user_id: str, revision: tuple) -> list[dict]:
    batch = _batches.get(user_id)
    if batch and batch.revision == revision and batch.expires > time.monotonic():
        return batch.items
    _batches.pop(user_id, None)
    return []


async def interests(conn, user_id: str) -> tuple[tuple, list[str]]:
    settings = settings_from_profile(await get_profile(conn, user_id))
    if not settings["memory_enabled"]:
        return (False,), []
    # Collapse permitted interests to catalog names locally. No learner details,
    # message text, arbitrary memory strings or private names enter the model prompt.
    cur = await conn.execute(
        "select id, updated_at, session_id, content from public.memories "
        "where user_id = %s and status = 'active' and not sensitive "
        "and attribution in ('learner', 'edited') and kind in ('preference', 'fact') "
        "order by updated_at desc, id desc limit 24",
        (user_id,),
    )
    rows = await cur.fetchall()
    topics = []
    for row in rows:
        text = row["content"].casefold()
        for subject, topic in TOPICS.items():
            terms = [topic["hanzi"], *topic["keywords"]]
            if subject not in topics and any(
                re.search(r"\b" + term + r"s?\b", text) if term.isascii() else term in text
                for term in terms
            ):
                topics.append(subject)
    return (True, *((r["id"], r["updated_at"], r["session_id"]) for r in rows)), topics


def candidates(hidden, recent, preferred, due):
    subjects = [key for key in TOPICS if key not in hidden]
    random.shuffle(subjects)
    # Recent is oldest first. Exhaust unseen subjects before repeating a premise.
    age = {key: i for i, key in enumerate(recent)}
    subjects.sort(key=lambda key: age.get(key, -1))
    fresh = [key for key in subjects if key not in age]
    revisit = next((key for key in preferred if key in fresh), None)
    practice = next((key for key in fresh if key != revisit and key in due), None)
    discover = next((key for key in fresh if key not in (revisit, practice)), None)
    first = [key for key in (revisit, discover, practice) if key]
    return first + [key for key in subjects if key not in first]


async def generate(llm, user_id, level, subjects, due, preferred):
    """Refill on explicit refresh only. Let concurrent requests use written options."""
    if not llm or user_id in _pending or not subjects:
        return []
    _pending.add(user_id)
    try:
        prompts = [
            {"subject": key, "review": due.get(key), "interest": key in preferred}
            for key in subjects[:6]
        ]
        instructions = (
            f"Write one different chat opener for each listed subject for HSK {level}. "
            "Use the given subject ID, natural simplified Mandarin question in zh, "
            "short idiomatic translation in en, and a possible short Mandarin answer in reply. "
            "For beginners use one simple choice or question. For advanced learners invite "
            "a reasoned opinion. Vary choices, tiny stories and opinions. A review word "
            "may be reused. Interests are only themes. Never mention memories, assume shared "
            "experiences or claim the learner likes or has done something. No links or markup."
        )
        with purpose("starters"):
            result = await asyncio.wait_for(llm.complete_json([
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(prompts, ensure_ascii=False)},
            ], Questions, max_tokens=780), timeout=12)
        items = []
        seen = set()
        for q in result.items:
            if q.subject not in subjects[:6] or q.subject in seen:
                continue
            if not all(re.search("[一-鿿]", s) for s in (q.zh, q.reply)):
                continue
            if not re.search("[a-zA-Z]", q.en) or re.search(
                r"https?:|www\.|[<>\n]|remember when|last time|you told me|上次|你说过",
                q.zh + q.en + q.reply, re.I,
            ):
                continue
            if any(item["zh"] == q.zh or item["en"] == q.en for item in items):
                continue
            items.append({"id": uuid4().hex, **q.model_dump()})
            seen.add(q.subject)
        return items
    except (LLMError, BudgetExceeded, PriceUnknown, TimeoutError):
        return []
    finally:
        _pending.discard(user_id)


async def suggestions(conn, user_id, llm, level, hidden, recent, refresh):
    memory_revision, preferred = await interests(conn, user_id)
    revision = (level, memory_revision)
    previous = cached(user_id, revision)
    if memory_revision[0]:
        cur = await conn.execute(
            "select meta ->> 'starter_subject' as subject from public.sessions "
            "where user_id = %s and kind = 'chat' and meta ? 'starter_subject' "
            "order by started_at desc limit 6", (user_id,)
        )
        recent = [row["subject"] for row in reversed(await cur.fetchall())] + recent
    cur = await conn.execute(
        "select w.hanzi from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.due <= now() and uw.reps > 0 "
        "order by uw.due limit 40", (user_id,)
    )
    words = [row["hanzi"] for row in await cur.fetchall()]
    due = {
        key: word
        for key, topic in TOPICS.items()
        for word in reversed(words)
        if word in topic["keywords"] or word == topic["hanzi"]
    }
    subjects = candidates(hidden, recent, preferred, due)
    available = {item["subject"]: item for item in previous if item["subject"] in subjects}
    unshown = [key for key in subjects if key not in recent]
    if refresh and not any(key in available for key in unshown):
        items = await generate(llm, user_id, level, unshown, due, preferred)
        if items:
            if (await interests(conn, user_id))[0] != memory_revision:
                return await suggestions(conn, user_id, llm, level, hidden, [], False)
            _batches[user_id] = Batch(revision, time.monotonic() + 1800, items)
            while len(_batches) > 128:
                _batches.popitem(last=False)
            available = {item["subject"]: item for item in items}
    generated = [key for key in unshown if key in available][:2]
    chosen = generated + [key for key in subjects if key not in generated]
    result = []
    for key in chosen[:3]:
        if key in generated:
            result.append(available[key])
            continue
        starts = TOPICS[key]["starts"]
        depth = min(2, (level - 1) // 2)
        # A matched review word should appear in the actual question when possible.
        match = next(
            (q for q in starts[:depth + 1] if key in due and due[key] in q["zh"]), None
        )
        result.append(match or starts[depth])
    return result
