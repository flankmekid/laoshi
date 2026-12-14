"""Topic chat, Review with laoshi, practice grading and session memory."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_llm
from app.schemas import (
    ChatMessageIn,
    ChatReply,
    ChatSummary,
    Correction,
    PracticeAnswerIn,
    PracticeGrade,
    PracticeSet,
    SessionExtraction,
    SessionIn,
)
from app.services.context import (
    build_prompt_context,
    normalize_style,
    prompt_materials,
)
from app.services.generation import complete_validated, complete_validated_many
from app.services.prompts import (
    mode_chat,
    mode_chat_opening,
    mode_extraction,
    mode_practice_grade,
    mode_practice_prompts,
    mode_summary,
)
from app.services.serializers import word_public
from app.services.sessions import (
    create_session,
    get_session,
    history_for_prompt,
    insert_message,
    message_public,
    transcript,
)
from app.services.speech import SpeechError, audio_url_or_none
from app.services.srs import apply_review
from app.services.store import (
    ensure_user,
    get_active_character,
    record_mistake,
    segment_with_status,
    settings_from_profile,
    vector_literal,
)
from app.timeutil import utcnow

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.sessions")


def _session_public(session: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(session["id"]),
        "kind": session["kind"],
        "topic": session.get("topic"),
        "started_at": session.get("started_at"),
        "ended_at": session.get("ended_at"),
        "summary": session.get("summary"),
        "meta": session.get("meta") or {},
    }


@router.post("/sessions", status_code=201)
async def start_session(
    body: SessionIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await get_active_character(
        conn, user.id, str(body.character_id) if body.character_id else None
    )
    topic = (body.topic or "").strip() or None

    if body.kind == "review":
        session = await create_session(conn, user.id, "review", topic, str(character["id"]))
        return {"session": _session_public(session), "opening": None}

    require_llm(request)
    session = await create_session(
        conn, user.id, "chat", topic or "daily life", str(character["id"])
    )
    try:
        turn = await _generate_chat_turn(
            request,
            conn,
            user.id,
            session,
            character,
            settings,
            user_text=None,
            history=[],
            opening=True,
        )
        message = await insert_message(
            conn,
            user.id,
            str(session["id"]),
            "assistant",
            turn["value"].reply,
            tokens=turn["tokens"],
            audio_url=turn["audio_url"],
            expression=turn["value"].expression,
            extra={"type": "chat_opening", "corrections": [], "validation": turn["validation"]},
        )
    except HTTPException:
        await conn.execute("delete from public.sessions where id = %s and user_id = %s", (session["id"], user.id))
        raise
    except Exception as e:
        await conn.execute("delete from public.sessions where id = %s and user_id = %s", (session["id"], user.id))
        log.exception("chat opening failed")
        raise HTTPException(status_code=502, detail="laoshi could not start the conversation") from e
    return {"session": _session_public(session), "opening": message_public(message)}


@router.get("/sessions/{session_id}")
async def read_session(
    session_id: str,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await get_session(conn, user.id, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session not found")
    cur = await conn.execute(
        "select id, session_id, role, text, tokens, audio_url, expression, extra, created_at "
        "from public.messages where session_id = %s and user_id = %s order by id limit 400",
        (session_id, user.id),
    )
    messages = [message_public(row) for row in await cur.fetchall()]
    return {"session": _session_public(session), "messages": messages}


@router.post("/sessions/{session_id}/messages")
async def send_chat_message(
    session_id: str,
    body: ChatMessageIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _require_session(conn, user.id, session_id)
    if session["kind"] != "chat":
        raise HTTPException(status_code=409, detail="this is not a chat session")
    if session["ended_at"] is not None:
        raise HTTPException(status_code=409, detail="this session has ended")
    require_llm(request)
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await _character_for_session(conn, user.id, session)

    history = await history_for_prompt(conn, session_id, limit=9)
    history.append({"role": "user", "content": body.text})
    try:
        turn = await _generate_chat_turn(
            request,
            conn,
            user.id,
            session,
            character,
            settings,
            user_text=body.text,
            history=history,
            opening=False,
        )
    except HTTPException:
        raise
    except Exception as e:
        log.exception("chat reply failed")
        raise HTTPException(status_code=502, detail="laoshi could not reply; try again") from e

    context = turn["context"]
    user_tokens = await segment_with_status(
        conn,
        user.id,
        body.text,
        target_ids=context.target_ids,
        known_ids=context.known_ids,
    )
    assistant_extra = {
        "type": "chat_reply",
        "corrections": turn["corrections"],
        "validation": turn["validation"],
    }
    async with conn.transaction():
        user_message = await insert_message(
            conn,
            user.id,
            session_id,
            "user",
            body.text,
            tokens=user_tokens,
            extra={"type": "chat_user"},
        )
        assistant_message = await insert_message(
            conn,
            user.id,
            session_id,
            "assistant",
            turn["value"].reply,
            tokens=turn["tokens"],
            audio_url=turn["audio_url"],
            expression=turn["value"].expression,
            extra=assistant_extra,
        )
    return {
        "user_message": message_public(user_message),
        "assistant_message": message_public(assistant_message),
        "corrections": turn["corrections"],
        "validation": turn["validation"],
    }


async def _generate_chat_turn(
    request: Request,
    conn: AsyncConnection,
    user_id: str,
    session: dict[str, Any],
    character: dict[str, Any],
    settings: dict[str, Any],
    *,
    user_text: str | None,
    history: list[dict[str, str]],
    opening: bool,
) -> dict[str, Any]:
    llm = require_llm(request)
    topic = session.get("topic") or "daily life"
    style = normalize_style(character)
    now = utcnow()
    relevance = f"{topic} {user_text or ''}".strip()
    context = await build_prompt_context(
        conn,
        user_id,
        character=character,
        settings=settings,
        topic=relevance,
        now=now,
        tz=request.app.state.settings.laoshi_tz,
    )
    memories, mistakes = await prompt_materials(
        conn,
        user_id,
        request.app.state.embedder,
        f"{topic}\n{user_text or ''}".strip(),
    )
    mode = (
        mode_chat_opening(topic=topic)
        if opening
        else mode_chat(
            topic=topic,
            inline_corrections=style.get("correction_strictness") == "inline",
        )
    )
    system = context.system_prompt(
        character=character, memories=memories, mistakes=mistakes, mode=mode
    )
    messages: list[dict[str, Any]] = [{"role": "system", "content": system}]
    if opening:
        messages.append({"role": "user", "content": "Start the conversation now."})
    else:
        messages.extend(history)
    value, tokens, result = await complete_validated(
        llm=llm,
        conn=conn,
        user_id=user_id,
        context=context,
        schema=ChatReply,
        messages=messages,
        get_text=lambda v: v.reply,
        temperature=0.7,
        max_tokens=500,
        model=settings.get("llm_model") or None,
    )
    speech = getattr(request.app.state, "speech", None)
    audio_url = (
        await audio_url_or_none(speech, text=value.reply, character=character, settings=settings)
        if speech is not None
        else None
    )
    corrections = (
        []
        if opening
        else [c.model_dump() for c in value.corrections]
    )
    return {
        "value": value,
        "tokens": tokens,
        "validation": {
            "passed": result.passed,
            "ratio": result.ratio,
            "unknown_count": result.unknown_count,
            "allowance": result.allowance,
        },
        "audio_url": audio_url,
        "corrections": corrections,
        "context": context,
    }


async def _character_for_session(
    conn: AsyncConnection, user_id: str, session: dict[str, Any]
) -> dict[str, Any]:
    character_id = str((session.get("meta") or {}).get("character_id") or "") or None
    return await get_active_character(conn, user_id, character_id)


async def _require_session(
    conn: AsyncConnection, user_id: str, session_id: str
) -> dict[str, Any]:
    session = await get_session(conn, user_id, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session not found")
    return session


@router.post("/sessions/{session_id}/practice")
async def create_practice(
    session_id: str,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _require_session(conn, user.id, session_id)
    if session["kind"] != "review":
        raise HTTPException(status_code=409, detail="practice belongs to a review session")
    if session["ended_at"] is not None:
        raise HTTPException(status_code=409, detail="this session has ended")
    require_llm(request)
    existing = await _existing_prompts(conn, user.id, session_id)
    if existing:
        return {"prompts": existing, "session_id": session_id}

    words = await _reviewed_words(conn, user.id, session)
    if not words:
        return {"prompts": [], "session_id": session_id}

    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await _character_for_session(conn, user.id, session)
    topic = " ".join(w["hanzi"] for w in words)
    context = await build_prompt_context(
        conn,
        user.id,
        character=character,
        settings=settings,
        topic=topic,
        now=utcnow(),
        tz=request.app.state.settings.laoshi_tz,
        extra_targets=words,
    )
    memories, mistakes = await prompt_materials(
        conn, user.id, request.app.state.embedder, topic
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
        user_id=user.id,
        context=context,
        schema=PracticeSet,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": "Write the practice prompts now."},
        ],
        get_texts=lambda v: [p.text for p in v.prompts],
        temperature=0.7,
        max_tokens=900,
        model=settings.get("llm_model") or None,
    )

    by_hanzi = {w["hanzi"]: w["id"] for w in words}
    used: set[int] = set()
    prompts = []
    async with conn.transaction():
        for index, (prompt, tokens, result) in enumerate(
            zip(value.prompts, token_lists, results)
        ):
            word_ids: list[int] = []
            for hanzi in prompt.target_hanzi:
                word_id = by_hanzi.get(hanzi)
                if word_id is not None and word_id not in word_ids:
                    word_ids.append(word_id)
            if not word_ids:
                for word in words:
                    if word["id"] not in used:
                        word_ids = [word["id"]]
                        break
            if not word_ids:
                word_ids = [words[index % len(words)]["id"]]
            used.update(word_ids)
            message = await insert_message(
                conn,
                user.id,
                session_id,
                "assistant",
                prompt.text,
                tokens=tokens,
                expression="neutral",
                extra={
                    "type": "practice_prompt",
                    "index": index,
                    "target_word_ids": word_ids,
                    "target_hanzi": prompt.target_hanzi,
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
                    "text": prompt.text,
                    "tokens": tokens,
                    "target_word_ids": word_ids,
                }
            )
    return {"prompts": prompts, "session_id": session_id}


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
    conn: AsyncConnection, user_id: str, session: dict[str, Any]
) -> list[dict[str, Any]]:
    cur = await conn.execute(
        "select distinct w.id, w.hanzi, w.pinyin, w.meanings, w.hsk_band "
        "from public.review_logs r "
        "join public.user_words uw on uw.id = r.user_word_id "
        "join public.words w on w.id = uw.word_id "
        "where r.user_id = %s and r.reviewed_at >= %s "
        "order by w.id",
        (user_id, session["started_at"]),
    )
    return list(await cur.fetchall())


@router.post("/sessions/{session_id}/practice/answer")
async def answer_practice(
    session_id: str,
    body: PracticeAnswerIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _require_session(conn, user.id, session_id)
    if session["kind"] != "review":
        raise HTTPException(status_code=409, detail="practice belongs to a review session")
    if session["ended_at"] is not None:
        raise HTTPException(status_code=409, detail="this session has ended")
    require_llm(request)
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
        grade: PracticeGrade = await request.app.state.llm.complete_json(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": f"Student answer: {body.answer}"},
            ],
            PracticeGrade,
            temperature=0.2,
            max_tokens=400,
            model=settings.get("llm_model") or None,
        )
    except HTTPException:
        raise
    except Exception as e:
        log.exception("practice grading failed")
        raise HTTPException(status_code=502, detail="laoshi could not grade that; try again") from e

    now = utcnow()
    async with conn.transaction():
        if not grade.correct and grade.mistake_category:
            await record_mistake(
                conn,
                user.id,
                grade.mistake_category,
                body.answer,
                grade.corrected_sentence or "",
            )
        # A review signal on the words the prompt practised.
        for word_id in target_ids:
            cur = await conn.execute(
                "select uw.id, uw.state, uw.step, uw.stability, uw.difficulty, uw.due, "
                "uw.last_review, uw.reps, uw.lapses, uw.last_rating "
                "from public.user_words uw where uw.user_id = %s and uw.word_id = %s",
                (user.id, word_id),
            )
            row = await cur.fetchone()
            if row is None:
                continue
            outcome = apply_review(row, 3 if grade.correct else 1, now)
            await conn.execute(
                "update public.user_words set state = %s, step = %s, stability = %s, "
                "difficulty = %s, due = %s, last_review = %s, reps = %s, lapses = %s, "
                "last_rating = %s where id = %s and user_id = %s",
                (
                    outcome.state,
                    outcome.step,
                    outcome.stability,
                    outcome.difficulty,
                    outcome.due,
                    outcome.last_review,
                    outcome.reps,
                    outcome.lapses,
                    outcome.last_rating,
                    row["id"],
                    user.id,
                ),
            )
            await conn.execute(
                "insert into public.review_logs "
                "(user_id, user_word_id, rating, reviewed_at, elapsed_days, scheduled_days) "
                "values (%s, %s, %s, %s, %s, %s)",
                (
                    user.id,
                    row["id"],
                    3 if grade.correct else 1,
                    now,
                    outcome.elapsed_days,
                    outcome.scheduled_days,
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
    session_id: str,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    session = await _require_session(conn, user.id, session_id)
    if session["ended_at"] is not None:
        return await _end_payload(conn, user, session, already_ended=True)

    profile, settings, character, style = await _ending_setup(conn, request, user, session)
    text = await transcript(conn, session_id)
    if not text:
        # Very short sessions still get a clean end.
        pass

    warning = None
    extraction: SessionExtraction | None = None
    summary_corrections: list[dict[str, Any]] = []
    summary_text: str | None = None
    llm = getattr(request.app.state, "llm", None)
    if llm is not None and text.strip():
        try:
            extraction = await llm.complete_json(
                [
                    {"role": "system", "content": mode_extraction()},
                    {"role": "user", "content": text},
                ],
                SessionExtraction,
                temperature=0.3,
                max_tokens=1400,
                model=settings.get("llm_model") or None,
            )
        except Exception:  # noqa: BLE001
            log.exception("memory extraction failed")
            warning = "memory extraction failed"
        if session["kind"] == "chat" and style.get("correction_strictness") == "summary":
            try:
                summary: ChatSummary = await llm.complete_json(
                    [
                        {"role": "system", "content": mode_summary()},
                        {"role": "user", "content": text},
                    ],
                    ChatSummary,
                    temperature=0.3,
                    max_tokens=1200,
                    model=settings.get("llm_model") or None,
                )
                summary_corrections = [c.model_dump() for c in summary.corrections]
                summary_text = summary.summary or None
            except Exception:  # noqa: BLE001
                log.exception("chat summary failed")
                warning = warning or "session summary failed"
    elif llm is None:
        warning = "LLM is not configured"

    saved_memories = 0
    if extraction is not None:
        saved_memories = await _store_extraction(request, conn, user.id, extraction)
        if extraction.summary and not summary_text:
            summary_text = extraction.summary

    if summary_text is None and extraction is not None:
        summary_text = extraction.summary or None
    if summary_text is None and session["kind"] == "review":
        summary_text = None

    corrections: list[dict[str, Any]] = []
    if session["kind"] == "chat":
        if style.get("correction_strictness") == "summary":
            corrections = summary_corrections
        else:
            corrections = await _inline_corrections(conn, user.id, session_id)

    meta = dict(session.get("meta") or {})
    meta["end_corrections"] = corrections
    await conn.execute(
        "update public.sessions set ended_at = now(), summary = %s, meta = %s::jsonb "
        "where id = %s and user_id = %s",
        (summary_text, json.dumps(meta, ensure_ascii=False), session_id, user.id),
    )
    fresh = await _require_session(conn, user.id, session_id)
    payload = await _end_payload(conn, user, fresh, already_ended=False)
    payload["memories_saved"] = saved_memories
    if warning:
        payload["warning"] = warning
    return payload


async def _ending_setup(conn, request, user, session):
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await _character_for_session(conn, user.id, session)
    style = normalize_style(character)
    return profile, settings, character, style


async def _store_extraction(
    request: Request, conn: AsyncConnection, user_id: str, extraction: SessionExtraction
) -> int:
    usable = [m for m in extraction.memories if m.content.strip()][:20]
    vectors: list[list[float] | None]
    if usable:
        try:
            vectors = list(
                await request.app.state.embedder.embed([m.content for m in usable])
            )
        except Exception:  # noqa: BLE001
            log.exception("memory embedding failed; storing without vectors")
            vectors = [None] * len(usable)
    else:
        vectors = []
    saved = 0
    async with conn.transaction():
        for memory, vector in zip(usable, vectors):
            cur = await conn.execute(
                "select 1 from public.memories where user_id = %s and content = %s limit 1",
                (user_id, memory.content.strip()),
            )
            if await cur.fetchone():
                continue
            await conn.execute(
                "insert into public.memories (user_id, kind, content, importance, embedding) "
                "values (%s, %s, %s, %s, %s::vector)",
                (
                    user_id,
                    memory.kind,
                    memory.content.strip()[:2000],
                    memory.importance,
                    vector_literal(vector) if vector else None,
                ),
            )
            saved += 1
        for mistake in extraction.mistakes:
            if mistake.example or mistake.correction:
                await record_mistake(
                    conn,
                    user_id,
                    mistake.category,
                    mistake.example,
                    mistake.correction,
                )
    return saved


async def _inline_corrections(
    conn: AsyncConnection, user_id: str, session_id: str
) -> list[dict[str, Any]]:
    cur = await conn.execute(
        "select extra from public.messages where session_id = %s and user_id = %s "
        "and extra ->> 'type' = 'chat_reply' order by id",
        (session_id, user_id),
    )
    corrections: list[dict[str, Any]] = []
    for row in await cur.fetchall():
        for correction in (row["extra"] or {}).get("corrections") or []:
            if correction.get("corrected") or correction.get("corrected_sentence"):
                corrections.append(correction)
    return corrections[:20]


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
    conn: AsyncConnection, user: AuthUser, session: dict[str, Any], *, already_ended: bool
) -> dict[str, Any]:
    session_id = str(session["id"])
    meta = session.get("meta") or {}
    corrections = meta.get("end_corrections")
    if corrections is None:
        corrections = (
            await _inline_corrections(conn, user.id, session_id)
            if session["kind"] == "chat"
            else []
        )
    return {
        "session_id": session_id,
        "kind": session["kind"],
        "summary": session.get("summary"),
        "corrections": corrections or [],
        "new_words": await _new_words_seen(conn, user.id, session_id),
        "already_ended": already_ended,
    }
