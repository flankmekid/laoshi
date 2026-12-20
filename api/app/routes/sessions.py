"""Guided practice after review, and the end-of-session summary."""

from __future__ import annotations

import json
import logging
import random
import re
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_llm
from app.schemas import ChatSummary, PracticeAnswerIn, PracticeGrade, PracticePrompt, PracticeSet
from app.services.context import build_prompt_context, normalize_style, prompt_materials
from app.services.corrections import guard_corrections
from app.services.exercises import build_exercise, similar_words
from app.services.generation import complete_validated_many
from app.services.learning import Evidence, record_evidence, weak_skills
from app.services.llm import LLMError
from app.services.prompts import mode_practice_grade, mode_practice_prompts, mode_summary
from app.services.serializers import word_public
from app.services.sessions import (
    create_session,
    insert_message,
    learner_text,
    message_public,
    require_session,
    session_public,
    transcript,
)
from app.services.store import (
    ensure_user,
    get_active_character,
    record_mistake,
    segment_with_status,
    settings_from_profile,
)
from app.services.usage import BudgetExceeded, PriceUnknown
from app.timeutil import study_day_start, utcnow

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.sessions")

MAX_EXERCISES = 6


@router.post("/sessions", status_code=201)
async def start_review_session(
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """A guided session with the teacher, after ordinary review."""
    await ensure_user(conn, user.id, user.email)
    character = await get_active_character(conn, user.id)
    session = await create_session(conn, user.id, "review", None, str(character["id"]))
    return {"session": session_public(session)}


async def _character_for_session(
    conn: AsyncConnection, user_id: str, session: dict[str, Any]
) -> dict[str, Any]:
    character_id = str((session.get("meta") or {}).get("character_id") or "") or None
    return await get_active_character(conn, user_id, character_id)


async def _open_review(conn: AsyncConnection, user_id: str, session_id: UUID) -> dict[str, Any]:
    session = await require_session(conn, user_id, str(session_id))
    if session["kind"] != "review":
        raise HTTPException(status_code=409, detail="practice belongs to a review session")
    if session["ended_at"] is not None:
        raise HTTPException(status_code=409, detail="this session has ended")
    return session


@router.post("/sessions/{session_id}/practice")
async def create_practice(
    session_id: UUID,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _open_review(conn, user.id, session_id)
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    day_start = study_day_start(utcnow(), request.app.state.settings.laoshi_tz)
    words = await _reviewed_words(conn, user.id, day_start)
    exercises = await _exercises(conn, user.id, words, settings["skill_focus"])
    answer = {"session_id": str(session_id), "exercises": exercises, "prompts": []}
    prompts = await _existing_prompts(conn, user.id, str(session_id))
    if prompts or not words:
        return {**answer, "prompts": prompts}
    if request.app.state.llm is None:
        return {**answer, "notice": "The teacher is offline, so this practice runs without AI."}
    try:
        prompts = await _write_prompts(request, conn, user.id, session, words, settings)
    except BudgetExceeded as e:
        return {**answer, "notice": str(e)}
    except (LLMError, PriceUnknown):
        log.exception("practice prompts failed")
        return {**answer, "notice": "The teacher could not write prompts right now."}
    return {**answer, "prompts": prompts}


async def _exercises(
    conn: AsyncConnection, user_id: str, words: list[dict[str, Any]], focus: list[str]
) -> list[dict[str, Any]]:
    """Up to six checks on today's words, each on the skill with the least evidence."""
    chosen = words[:MAX_EXERCISES]
    skills = await weak_skills(conn, user_id, [word["id"] for word in chosen], focus)
    others = await similar_words(conn, chosen)
    return [build_exercise(skills[w["id"]], w, others, random.Random()) for w in chosen]


def _practice_task(prompt: PracticePrompt, target: str) -> str:
    """Render the same instruction for tokenization, display and grading."""
    text = prompt.text.strip()
    clue = prompt.clue.strip()
    chinese = re.search(r"[\u3400-\u9fff]", text)
    if prompt.target_hanzi == [target] and text:
        if prompt.kind == "translate" and not chinese and re.fullmatch(
            r"[A-Za-z][^:\n_]*", text
        ):
            return f"Translate into Chinese using {target}.\n{text}"
        if chinese and not re.search(r"[a-zA-Z]", text):
            if prompt.kind == "reply" and text.endswith(("?", "？")) and "_" not in text:
                return f"Answer in Chinese using {target}.\n{text}"
            if (
                prompt.kind == "gap"
                and text.count("_") == 3
                and "___" in text
                and target not in text
                and re.search("[a-zA-Z]", clue)
                and not re.search(r"[\u3400-\u9fff]", clue)
            ):
                return f"The missing word means “{clue}”. Write the full sentence in Chinese.\n{text}"
    return f"Write one Chinese sentence using {target}."


def _practice_tasks(value: PracticeSet, words: list[dict[str, Any]]) -> list[tuple[str, str]]:
    targets = [w["hanzi"] for w in words]
    tasks = []
    for index, prompt in enumerate(value.prompts):
        target = next(
            (h for h in prompt.target_hanzi if h in targets), targets[index % len(targets)]
        )
        tasks.append((_practice_task(prompt, target), target))
    return tasks


async def _write_prompts(
    request: Request,
    conn: AsyncConnection,
    user_id: str,
    session: dict[str, Any],
    words: list[dict[str, Any]],
    settings: dict[str, Any],
) -> list[dict[str, Any]]:
    session_id = str(session["id"])
    character = await _character_for_session(conn, user_id, session)
    topic = " ".join(w["hanzi"] for w in words)
    context = await build_prompt_context(
        conn,
        user_id,
        character=character,
        settings=settings,
        topic=topic,
        now=utcnow(),
        tz=request.app.state.settings.laoshi_tz,
        extra_targets=words,
    )
    memories, mistakes = await prompt_materials(
        conn, user_id, request.app.state.embedder, topic
    )
    system = context.system_prompt(
        character=character,
        memories=memories,
        mistakes=mistakes,
        mode=mode_practice_prompts(words=words),
    )
    value, token_lists, results = await complete_validated_many(
        llm=request.app.state.llm,
        conn=conn,
        user_id=user_id,
        context=context,
        schema=PracticeSet,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": "Write the practice prompts now."},
        ],
        get_texts=lambda v: [text for text, _ in _practice_tasks(v, words)],
        temperature=0.7,
        max_tokens=900,
        model=settings.get("llm_model") or None,
    )

    by_hanzi = {w["hanzi"]: w["id"] for w in words}
    prompts = []
    async with conn.transaction():
        for index, ((text, target), tokens, result) in enumerate(
            zip(_practice_tasks(value, words), token_lists, results)
        ):
            word_ids = [by_hanzi[target]]
            message = await insert_message(
                conn,
                user_id,
                session_id,
                "assistant",
                text,
                tokens=tokens,
                expression="neutral",
                extra={
                    "type": "practice_prompt",
                    "index": index,
                    "target_word_ids": word_ids,
                    "target_hanzi": [target],
                    "validation": {
                        "passed": result.passed,
                        "ratio": result.ratio,
                        "unknown_count": result.unknown_count,
                        "allowance": result.allowance,
                    },
                },
            )
            prompts.append(
                {
                    "index": index,
                    "message_id": message["id"],
                    "text": text,
                    "tokens": tokens,
                    "target_word_ids": word_ids,
                }
            )
    return prompts


async def _existing_prompts(
    conn: AsyncConnection, user_id: str, session_id: str
) -> list[dict[str, Any]]:
    cur = await conn.execute(
        "select id, text, tokens, extra from public.messages "
        "where session_id = %s and user_id = %s and role = 'assistant' "
        "and extra ->> 'type' = 'practice_prompt' order by (extra ->> 'index')::int",
        (session_id, user_id),
    )
    prompts = []
    for row in await cur.fetchall():
        extra = row["extra"] or {}
        prompts.append(
            {
                "index": extra.get("index"),
                "message_id": row["id"],
                "text": row["text"],
                "tokens": row["tokens"] or [],
                "target_word_ids": extra.get("target_word_ids") or [],
            }
        )
    return prompts


async def _reviewed_words(
    conn: AsyncConnection, user_id: str, day_start: datetime
) -> list[dict[str, Any]]:
    """Today's reviewed words, hardest first."""
    cur = await conn.execute(
        "select w.* from public.words w join ("
        "  select uw.word_id, min(r.rating) as worst, max(r.reviewed_at) as latest "
        "  from public.review_logs r join public.user_words uw on uw.id = r.user_word_id "
        "  where r.user_id = %s and r.reviewed_at >= %s group by uw.word_id"
        ") today on today.word_id = w.id order by today.worst, today.latest desc limit 12",
        (user_id, day_start),
    )
    return [word_public(row) for row in await cur.fetchall()]


@router.post("/sessions/{session_id}/practice/answer")
async def answer_practice(
    session_id: UUID,
    body: PracticeAnswerIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _open_review(conn, user.id, session_id)
    cur = await conn.execute(
        "select id, text, extra from public.messages "
        "where session_id = %s and user_id = %s and role = 'assistant' "
        "and extra ->> 'type' = 'practice_prompt' "
        "and (extra ->> 'index')::int = %s",
        (session_id, user.id, body.index),
    )
    prompt_row = await cur.fetchone()
    if prompt_row is None:
        raise HTTPException(status_code=404, detail="practice prompt not found")
    llm = require_llm(request)
    target_ids = [int(x) for x in (prompt_row["extra"].get("target_word_ids") or [])]
    if not target_ids:
        raise HTTPException(status_code=409, detail="this prompt has no target words")

    cur = await conn.execute(
        "select id, hanzi, pinyin, meanings, hsk_band from public.words where id = any(%s)",
        (target_ids,),
    )
    target_words = list(await cur.fetchall())

    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await _character_for_session(conn, user.id, session)
    context = await build_prompt_context(
        conn,
        user.id,
        character=character,
        settings=settings,
        topic=prompt_row["text"],
        now=utcnow(),
        tz=request.app.state.settings.laoshi_tz,
        extra_targets=target_words,
    )
    memories, mistakes = await prompt_materials(
        conn, user.id, request.app.state.embedder, prompt_row["text"]
    )
    system = context.system_prompt(
        character=character,
        memories=memories,
        mistakes=mistakes,
        mode=mode_practice_grade(prompt=prompt_row["text"], target_words=target_words),
    )
    try:
        grade: PracticeGrade = await llm.complete_json(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": f"Student answer: {body.answer}"},
            ],
            PracticeGrade,
            temperature=0.2,
            max_tokens=400,
            model=settings.get("llm_model") or None,
        )
    except LLMError as e:
        log.exception("practice grading failed")
        raise HTTPException(status_code=502, detail="laoshi could not grade that; try again") from e

    async with conn.transaction():
        if not grade.correct and grade.mistake_category:
            await record_mistake(
                conn,
                user.id,
                grade.mistake_category,
                body.answer,
                grade.corrected_sentence or "",
                str(session_id),
            )
        # Evidence for later practice. A model's opinion never becomes an FSRS rating.
        for word_id in target_ids:
            await record_evidence(
                conn,
                user.id,
                Evidence(
                    skill="production",
                    source="practice",
                    result="success" if grade.correct else "fail",
                    word_id=word_id,
                    session_id=str(session_id),
                ),
            )

        user_tokens = await segment_with_status(
            conn, user.id, body.answer, target_ids=set(target_ids), known_ids=context.known_ids
        )
        user_message = await insert_message(
            conn,
            user.id,
            session_id,
            "user",
            body.answer,
            tokens=user_tokens,
            extra={"type": "practice_answer", "index": body.index},
        )
        feedback_text = _feedback_text(grade)
        assistant_message = await insert_message(
            conn,
            user.id,
            session_id,
            "assistant",
            feedback_text,
            expression="happy" if grade.correct else "gentle_disappointed",
            extra={
                "type": "practice_grade",
                "index": body.index,
                "grade": grade.model_dump(),
            },
        )
    return {
        "correct": grade.correct,
        "corrected_sentence": grade.corrected_sentence,
        "mistake_category": grade.mistake_category,
        "note": grade.note,
        "feedback": message_public(assistant_message),
        "user_message": message_public(user_message),
        "target_word_ids": target_ids,
    }


def _feedback_text(grade: PracticeGrade) -> str:
    if grade.correct:
        return grade.note or "Good job!"
    if grade.corrected_sentence:
        return f"Try: {grade.corrected_sentence}" + (f" {grade.note}" if grade.note else "")
    return grade.note or "Almost. Try the prompt once more."


@router.post("/sessions/{session_id}/end")
async def end_session(
    session_id: UUID,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    """Close a session with a recap. Facts are extracted later by the worker."""
    session = await require_session(conn, user.id, str(session_id))
    if session["ended_at"] is not None:
        return await _end_payload(conn, user.id, session)

    settings = settings_from_profile(await ensure_user(conn, user.id, user.email))
    character = await _character_for_session(conn, user.id, session)
    summary_text = session["summary"]
    warning = None
    corrections: list[dict[str, Any]] = []
    if session["kind"] == "chat":
        corrections = await _inline_corrections(conn, user.id, str(session_id))
        llm = request.app.state.llm
        if llm is not None:
            try:
                summary: ChatSummary = await llm.complete_json(
                    [
                        {"role": "system", "content": mode_summary()},
                        {"role": "user", "content": await transcript(conn, str(session_id))},
                    ],
                    ChatSummary,
                    temperature=0.3,
                    max_tokens=1200,
                    model=settings["llm_model"] or None,
                )
                summary_text = summary.summary or summary_text
                if normalize_style(character)["correction_strictness"] == "summary":
                    said = await learner_text(conn, str(session_id))
                    corrections = guard_corrections(summary.corrections, said)
            except (LLMError, BudgetExceeded, PriceUnknown):
                log.exception("chat summary failed")
                warning = "The summary could not be written."

    await conn.execute(
        "update public.sessions set ended_at = now(), summary = %s, "
        "meta = meta || %s::jsonb where id = %s and user_id = %s",
        (
            summary_text,
            json.dumps({"end_corrections": corrections}, ensure_ascii=False),
            session_id,
            user.id,
        ),
    )
    fresh = await require_session(conn, user.id, str(session_id))
    payload = await _end_payload(conn, user.id, fresh)
    if warning:
        payload["warning"] = warning
    return payload


async def _inline_corrections(
    conn: AsyncConnection, user_id: str, session_id: str
) -> list[dict[str, Any]]:
    """Corrections already shown. Chats from before V2 keep them on the teacher's message."""
    cur = await conn.execute(
        "select extra -> 'corrections' as corrections from public.messages "
        "where session_id = %s and user_id = %s "
        "and jsonb_typeof(extra -> 'corrections') = 'array' order by id",
        (session_id, user_id),
    )
    found = [c for row in await cur.fetchall() for c in row["corrections"] if c.get("corrected")]
    return found[:20]


async def _new_words_seen(
    conn: AsyncConnection, user_id: str, session_id: str
) -> list[dict[str, Any]]:
    cur = await conn.execute(
        "select w.id, w.hanzi, w.traditional, w.pinyin, w.pinyin_numbered, w.meanings, "
        "w.hsk_band, w.frequency_rank, w.source, w.pos, w.example_zh, w.example_pinyin, "
        "w.example_en, count(*) as times "
        "from public.messages m "
        "cross join lateral jsonb_array_elements(m.tokens) t "
        "join public.words w on w.id = (t ->> 'word_id')::bigint "
        "where m.session_id = %s and m.user_id = %s and m.role = 'assistant' "
        "and (t ->> 'is_new')::boolean "
        "and not exists (select 1 from public.user_words uw "
        "                where uw.user_id = %s and uw.word_id = w.id) "
        "group by w.id, w.hanzi, w.traditional, w.pinyin, w.pinyin_numbered, w.meanings, "
        "w.hsk_band, w.frequency_rank, w.source, w.pos, w.example_zh, w.example_pinyin, w.example_en "
        "order by times desc, w.id limit 60",
        (session_id, user_id, user_id),
    )
    words = []
    for row in await cur.fetchall():
        item = word_public(row)
        item["times"] = row["times"]
        words.append(item)
    return words


async def _end_payload(
    conn: AsyncConnection, user_id: str, session: dict[str, Any]
) -> dict[str, Any]:
    session_id = str(session["id"])
    return {
        "session_id": session_id,
        "kind": session["kind"],
        "summary": session["summary"],
        "corrections": (session["meta"] or {}).get("end_corrections") or [],
        "new_words": await _new_words_seen(conn, user_id, session_id),
    }
