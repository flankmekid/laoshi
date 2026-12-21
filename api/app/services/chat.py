"""Chat turns: streamed, validated and stored phrase by phrase.

A turn runs in a background task, so a closed tab or a dropped connection does not
lose the reply. Each checked phrase is written to the database before it is shown,
which means a client can reconnect with the same turn id at any point and never sees
a duplicate or a rewritten sentence. The send lock is the `streaming` row in
chat_turns. It expires with its lease if the process dies.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from itertools import groupby
from typing import Any
from uuid import UUID

from psycopg import AsyncConnection
from psycopg.errors import UniqueViolation
from pydantic import ValidationError

from app.schemas import ChatDone, ChatPhrase, ChatTitle, RollingSummary
from app.services.chat_titles import sanitize_title
from app.services.codeswitch import validate
from app.services.context import (
    PromptContext,
    build_prompt_context,
    normalize_style,
    prompt_materials,
)
from app.services.corrections import guard_corrections
from app.services.friendship import complete_exchange, friendship, guidance
from app.services.learning import Evidence, record_evidence
from app.services.llm import LLMError, LLMFormatError, ProviderHTTPError, parse_json_object
from app.services.prompts import (
    CHAT_LINE_FORMAT,
    is_yue,
    mode_chat,
    mode_chat_title,
    mode_roleplay_opening,
    mode_rolling_summary,
)
from app.services.boundaries import boundary
from app.services.search import reference_block
from app.services.sessions import MESSAGE_COLUMNS, get_session, message_public
from app.services.store import (
    get_active_character,
    get_profile,
    segment_with_status,
    settings_from_profile,
)
from app.services.suggestions import note_words
from app.services.tokenize import CJK_CHAR
from app.services.usage import BudgetExceeded, PriceUnknown, billing, purpose
from app.timeutil import utcnow

log = logging.getLogger("laoshi.chat")

TURN_SECONDS = 90
LEASE_SECONDS = 120
MAX_PHRASES = 24
MAX_TOKENS = 900
HISTORY_MESSAGES = 40
HISTORY_CHARS = 12_000
HISTORY_IMAGE_MESSAGES = 2
SUMMARIZE_AFTER = 36
KEEP_VERBATIM = 14

FAILURES = {
    "provider_auth": "The AI provider denied access. Check the server's API key and permissions.",
    "provider_credit": "The AI provider requires payment. Check the account balance.",
    "provider_limit": "The AI provider is rate limiting requests. Wait a minute before retrying.",
    "provider_request": "The AI provider rejected the request. Check the model settings.",
    "provider_unavailable": "The AI service couldn't finish the request. Try again shortly.",
    "reply_format": "Yue's reply could not be read. Try again.",
    "timeout": "The reply took too long.",
    "daily_budget": "The daily AI spending limit was reached.",
    "unpriced_model": "Set a price for this model on the server.",
    "reply_failed": "The server couldn't finish the reply. Try again.",
}


def provider_failure(error: LLMError) -> str:
    if isinstance(error, LLMFormatError):
        return "reply_format"
    if isinstance(error, ProviderHTTPError):
        return {
            401: "provider_auth", 403: "provider_auth", 402: "provider_credit",
            429: "provider_limit", 400: "provider_request", 404: "provider_request",
            422: "provider_request",
        }.get(error.status, "provider_unavailable")
    return "provider_unavailable"


def _chat_phrase(value: dict[str, Any]) -> ChatPhrase:
    # Providers sometimes emit null for omitted optional fields.
    fields = {k: v for k, v in value.items() if v is not None}
    if "t" not in fields and "text" in fields and "done" not in fields:
        fields["t"] = fields["text"]
    return ChatPhrase.model_validate(fields)


class TurnBusy(RuntimeError):
    """Another reply in this chat is still being written."""


class ObjectStream:
    """Pull complete JSON objects out of streamed text, skipping anything broken."""

    def __init__(self) -> None:
        self._buffer = ""
        self._decoder = json.JSONDecoder()

    def feed(self, text: str) -> list[dict[str, Any]]:
        self._buffer += text
        found: list[dict[str, Any]] = []
        while (start := self._buffer.find("{")) >= 0:
            try:
                value, end = self._decoder.raw_decode(self._buffer, start)
            except json.JSONDecodeError:
                # A new object on a later line means this one will never complete.
                following = self._buffer.find("\n{", start + 1)
                if following < 0:
                    break
                self._buffer = self._buffer[following + 1 :]
                continue
            self._buffer = self._buffer[end:]
            found.append(value)
        return found


def join_phrases(left: str, right: str) -> str:
    """Chinese runs together. Anything touching a Latin word needs a space."""
    if not left:
        return right
    after_chinese = CJK_CHAR.search(left[-1]) or left[-1] in "。！？，、；：…”》"
    if after_chinese and CJK_CHAR.search(right[0]):
        return left + right
    return f"{left} {right}"


@dataclass
class LiveTurn:
    """Events of one running turn. Every follower replays them from the start."""

    events: list[dict[str, Any]] = field(default_factory=list)
    finished: bool = False
    changed: asyncio.Condition = field(default_factory=asyncio.Condition)

    async def emit(self, event: dict[str, Any]) -> None:
        async with self.changed:
            self.events.append(event)
            self.changed.notify_all()

    async def finish(self) -> None:
        async with self.changed:
            self.finished = True
            self.changed.notify_all()

    async def follow(self) -> AsyncIterator[dict[str, Any]]:
        position = 0
        while True:
            async with self.changed:
                await self.changed.wait_for(
                    lambda: position < len(self.events) or self.finished
                )
                ready = self.events[position:]
            if not ready:
                return
            position += len(ready)
            for event in ready:
                yield event


async def release_expired(conn: AsyncConnection, session_id: str | None = None) -> None:
    """Free the send lock of replies whose process died."""
    await conn.execute(
        "update public.chat_turns t set finished_at = now(), status = case when exists ("
        "  select 1 from public.messages m where m.turn_id = t.id and m.role = 'assistant') "
        "then 'interrupted' else 'failed' end, error = coalesce(error, 'connection_lost') "
        "where status = 'streaming' and lease_until < now() "
        "and (%s::uuid is null or session_id = %s::uuid)",
        (session_id, session_id),
    )


async def get_turn(conn: AsyncConnection, user_id: str, turn_id: UUID) -> dict[str, Any] | None:
    cur = await conn.execute(
        "select * from public.chat_turns where id = %s and user_id = %s", (turn_id, user_id)
    )
    return await cur.fetchone()


async def open_turn(
    conn: AsyncConnection,
    user_id: str,
    session_id: str,
    turn_id: UUID,
    *,
    text: str = "",
    image_ids: list[UUID] | None = None,
) -> bool:
    """Take the send lock and store the learner's message.

    Returns False when this turn already has an answer. A failed turn with no visible
    reply runs again under the same id, so a retry never duplicates the question.
    """
    await release_expired(conn, session_id)
    try:
        async with conn.transaction():
            cur = await conn.execute(
                "insert into public.chat_turns (id, user_id, session_id, lease_until) "
                "values (%s, %s, %s, now() + make_interval(secs => %s)) "
                "on conflict (id) do update set status = 'streaming', error = null, "
                "finished_at = null, lease_until = excluded.lease_until "
                "where chat_turns.user_id = excluded.user_id "
                "and chat_turns.session_id = excluded.session_id and chat_turns.status = 'failed' "
                "returning id",
                (turn_id, user_id, session_id, LEASE_SECONDS),
            )
            if await cur.fetchone() is None:
                return False
            if text or image_ids:
                cur = await conn.execute(
                    "insert into public.messages (user_id, session_id, role, text, extra, turn_id) "
                    "values (%s, %s, 'user', %s, '{\"type\":\"chat_user\"}'::jsonb, %s) "
                    "on conflict (turn_id, role, part) where turn_id is not null "
                    "do update set text = messages.text returning id",
                    (user_id, session_id, text, turn_id),
                )
                message_id = (await cur.fetchone())["id"]
                await conn.execute(
                    "update public.chat_images set session_id = %s, message_id = %s "
                    "where user_id = %s and id = any(%s) and message_id is null",
                    (session_id, message_id, user_id, image_ids or []),
                )
    except UniqueViolation as e:
        raise TurnBusy from e
    return True


async def with_images(
    conn: AsyncConnection, messages: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Attach image links to the public form of these messages."""
    cur = await conn.execute(
        "select id, message_id, width, height from public.chat_images "
        "where message_id = any(%s) order by created_at, id",
        ([message["id"] for message in messages],),
    )
    by_message: dict[int, list[dict[str, Any]]] = {}
    for row in await cur.fetchall():
        by_message.setdefault(row["message_id"], []).append(
            {"url": f"/api/images/{row['id']}", "width": row["width"], "height": row["height"]}
        )
    return [{**message, "images": by_message.get(message["id"], [])} for message in messages]


async def turn_messages(conn: AsyncConnection, turn_id: UUID) -> list[dict[str, Any]]:
    cur = await conn.execute(
        f"select {MESSAGE_COLUMNS} from public.messages where turn_id = %s "
        "order by role desc, part",
        (turn_id,),
    )
    return await with_images(conn, [message_public(row) for row in await cur.fetchall()])


def _reply_lines(rows: list[dict[str, Any]], learner: dict[str, Any] | None) -> str:
    """One past reply in CHAT_LINE_FORMAT. Shown as prose, the model copies that and drops JSON."""
    lines: list[dict[str, Any]] = []
    for bubble, row in enumerate(rows, 1):
        phrases = row["extra"].get("phrases") or [
            {"text": row["text"], "en": row["translation"] or ""}
        ]
        for phrase in phrases:
            line = {"b": bubble, "t": phrase["text"]}
            if phrase["en"]:
                line["en"] = phrase["en"]
            lines.append(line)
    notes = learner["extra"] if learner else {}
    lines.append(
        {
            "done": True,
            "expression": rows[-1]["expression"] or "neutral",
            "corrections": notes.get("corrections") or [],
            "tips": notes.get("tips") or [],
        }
    )
    return "\n".join(json.dumps(line, ensure_ascii=False) for line in lines)


async def _history(conn: AsyncConnection, session: dict[str, Any]) -> list[dict[str, Any]]:
    """Recent messages in model form. Older ones are covered by the rolling summary."""
    cur = await conn.execute(
        "select id, role, text, translation, expression, extra, turn_id "
        "from public.messages where session_id = %s and id > %s "
        "and role in ('user', 'assistant') and not memory_excluded order by id desc limit %s",
        (session["id"], session["rolling_summary_until"], HISTORY_MESSAGES),
    )
    rows: list[dict[str, Any]] = []
    size = 0
    for row in await cur.fetchall():
        size += len(row["text"])
        if rows and size > HISTORY_CHARS:
            break
        rows.append(row)
    cur = await conn.execute(
        "select message_id, media_type, content from public.chat_images where message_id in ("
        "  select distinct message_id from public.chat_images where message_id = any(%s) "
        "  order by message_id desc limit %s) order by created_at, id",
        ([row["id"] for row in rows], HISTORY_IMAGE_MESSAGES),
    )
    images: dict[int, list[dict[str, Any]]] = {}
    for image in await cur.fetchall():
        encoded = base64.b64encode(image["content"]).decode("ascii")
        images.setdefault(image["message_id"], []).append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{image['media_type']};base64,{encoded}"},
            }
        )
    out = []
    learner = None
    # The bubbles of one turn were one model reply. Messages without a turn stand alone.
    for (role, _), group in groupby(
        reversed(rows), key=lambda row: (row["role"], row["turn_id"] or row["id"])
    ):
        messages = list(group)
        if role == "assistant":
            out.append({"role": role, "content": _reply_lines(messages, learner)})
            learner = None
            continue
        learner = messages[0]
        content: Any = learner["text"]
        if learner["id"] in images:
            content = [{"type": "text", "text": content or "(image)"}, *images[learner["id"]]]
        out.append({"role": role, "content": content})
    return out


@dataclass
class Reply:
    """What has been shown so far in one turn."""

    bubbles: dict[int, dict[str, Any]] = field(default_factory=dict)
    tokens: list[dict[str, Any]] = field(default_factory=list)
    phrases: int = 0
    done: ChatDone | None = None


class ChatEngine:
    """Runs replies. ``state`` is the FastAPI app state with the shared services."""

    def __init__(self, state: Any) -> None:
        self._state = state
        self._live: dict[UUID, LiveTurn] = {}
        self._tasks: set[asyncio.Task] = set()

    def start(self, user_id: str, session_id: str, turn_id: UUID) -> None:
        turn = LiveTurn()
        self._live[turn_id] = turn
        task = asyncio.create_task(self._run(user_id, session_id, turn_id, turn))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def drain(self) -> None:
        """Wait for running replies, so a restart does not cut one off."""
        if self._tasks:
            await asyncio.wait(self._tasks, timeout=20)

    async def events(self, user_id: str, turn_id: UUID) -> AsyncIterator[dict[str, Any]]:
        """Follow a running turn, or describe a finished one. The caller checks ownership."""
        live = self._live.get(turn_id)
        if live is not None:
            async for event in live.follow():
                yield event
            return
        async with self._state.db.pool.connection() as conn:
            await release_expired(conn)
            turn = await get_turn(conn, user_id, turn_id)
            if turn is None:
                return
            messages = await turn_messages(conn, turn_id)
        if turn["status"] == "streaming":
            yield {"type": "pending", "retry_ms": 3000, "messages": messages}
        elif turn["status"] == "complete":
            yield {"type": "done", "status": "complete", "messages": messages}
        else:
            yield {
                "type": "error",
                "code": turn["error"],
                "detail": FAILURES.get(turn["error"], "The reply was cut off."),
                "status": turn["status"],
                "messages": messages,
            }

    async def _run(self, user_id: str, session_id: str, turn_id: UUID, turn: LiveTurn) -> None:
        reply = Reply()
        error: dict[str, Any] | None = None
        try:
            with billing(user_id, "chat"):
                try:
                    async with asyncio.timeout(TURN_SECONDS):
                        await self._reply(user_id, session_id, turn_id, turn, reply)
                except BudgetExceeded as e:
                    error = {"code": "daily_budget", "detail": str(e)}
                except PriceUnknown as e:
                    error = {"code": "unpriced_model", "detail": str(e)}
                except TimeoutError:
                    error = {"code": "timeout", "detail": "The reply took too long."}
                except LLMError as exc:
                    code = provider_failure(exc)
                    log.warning("chat turn %s failed: %s (%s)", turn_id, code, type(exc).__name__)
                    error = {"code": code, "detail": FAILURES[code]}
                except Exception:  # noqa: BLE001 - every failure must release the send lock
                    log.exception("chat turn %s failed", turn_id)
                    error = {"code": "reply_failed", "detail": FAILURES["reply_failed"]}
                await self._close(turn_id, turn, reply, error)
                if error is None:
                    await self._after(user_id, session_id, turn_id, turn)
        except Exception:  # noqa: BLE001 - the lease releases the lock if even closing failed
            log.exception("finishing chat turn %s failed", turn_id)
        finally:
            await turn.finish()
            self._live.pop(turn_id, None)

    async def _close(
        self, turn_id: UUID, turn: LiveTurn, reply: Reply, error: dict[str, Any] | None
    ) -> None:
        status = "complete" if error is None else "interrupted" if reply.bubbles else "failed"
        if error and status == "interrupted" and error["code"] == "reply_failed":
            error["detail"] = "The reply was cut off. Write again to go on."
        async with self._state.db.pool.connection() as conn:
            if error is None:
                await complete_exchange(conn, turn_id, self._state.settings.laoshi_tz)
            else:
                await conn.execute(
                    "update public.chat_turns set status = %s, error = %s, finished_at = now() "
                    "where id = %s and status = 'streaming'",
                    (status, error["code"], turn_id),
                )
            messages = await turn_messages(conn, turn_id)
        kind = {"type": "error", **error} if error else {"type": "done"}
        await turn.emit({**kind, "status": status, "messages": messages})

    async def _reply(
        self, user_id: str, session_id: str, turn_id: UUID, turn: LiveTurn, reply: Reply
    ) -> None:
        state = self._state
        async with state.db.pool.connection() as conn:
            messages = await turn_messages(conn, turn_id)
            learner = next((m for m in messages if m["role"] == "user"), None)
            session = await get_session(conn, user_id, session_id)
            settings = settings_from_profile(await get_profile(conn, user_id))
        if learner is not None:
            await turn.emit({"type": "user", "message": learner})
        text = learner["text"] if learner else ""

        can_search = state.search is not None and settings["web_lookup"]
        sources = await self._look_up(text, turn) if text and can_search else []

        async with state.db.pool.connection() as conn:
            character = await get_active_character(
                conn, user_id, (session["meta"] or {}).get("character_id")
            )
            request, context = await self._request(
                conn, user_id, session, character, settings, learner, sources, can_search
            )
            if learner is not None:
                tokens = await segment_with_status(
                    conn, user_id, text, context.target_ids, context.known_ids
                )
                await conn.execute(
                    "update public.messages set tokens = %s::jsonb where id = %s",
                    (json.dumps(tokens, ensure_ascii=False), learner["id"]),
                )

        # At most three metered calls. Never replay a visible bubble.
        fallback = False
        for attempt in range(3):
            try:
                # Moderate the complete response, including split phrases, before emitting it.
                batch = []
                interrupted = None
                if fallback:
                    batch.append(await self._single_phrase(request, settings["llm_model"]))
                else:
                    try:
                        async for phrase in self._phrases(request, reply, settings["llm_model"]):
                            if len(batch) < MAX_PHRASES:
                                batch.append(phrase)
                    except LLMError as error:
                        if not batch:
                            raise
                        interrupted = error
                fields = [p.t for p in batch] + [p.en for p in batch]
                if reply.done:
                    fields.append(reply.done.model_dump_json())
                if (boundary(" ".join(fields), output=True)
                        or boundary("".join(fields), output=True)):
                    batch = [ChatPhrase(t="Let’s rephrase that. What would you like to learn?")]
                    reply.done = None
                for phrase in batch:
                    message = await self._show(
                        user_id, session_id, turn_id, reply, phrase, context, sources
                    )
                    await turn.emit({"type": "bubble", "message": message})
                if interrupted:
                    raise interrupted
                if reply.bubbles:
                    break
                raise LLMFormatError("the model produced no usable phrase")
            except LLMError as exc:
                code = provider_failure(exc)
                if reply.bubbles or attempt == 2:
                    raise
                if code == "reply_format":
                    fallback = True
                elif code != "provider_unavailable" or attempt or fallback:
                    raise
                log.warning("chat turn %s: retrying after %s", turn_id, code)
                reply.done = None

        done = reply.done or ChatDone(done=True)
        async with state.db.pool.connection() as conn:
            await conn.execute(
                "update public.messages set expression = %s where id = %s",
                (done.expression, reply.bubbles[max(reply.bubbles)]["id"]),
            )
            if learner is not None:
                await self._annotate(conn, user_id, session_id, learner, done, character,
                                     casual=session["mode"] == "free")

    async def _look_up(self, text: str, turn: LiveTurn) -> list[dict[str, Any]]:
        try:
            query = await self._state.search.plan(self._state.llm, text)
            if not query:
                return []
            await turn.emit({"type": "status", "status": "searching"})
            return await self._state.search.find(query)
        except LLMError:
            log.warning("search planning failed; answering without a lookup")
            return []

    async def _request(
        self,
        conn: AsyncConnection,
        user_id: str,
        session: dict[str, Any],
        character: dict[str, Any],
        settings: dict[str, Any],
        learner: dict[str, Any] | None,
        sources: list[dict[str, Any]],
        can_search: bool,
    ) -> tuple[list[dict[str, Any]], PromptContext]:
        scenario = (session["meta"] or {}).get("scenario") if session["mode"] == "roleplay" else None
        topic = session["topic"] or ""
        text = learner["text"] if learner else ""
        key_words = [str(word) for word in (scenario or {}).get("key_words") or []]
        context = await build_prompt_context(
            conn,
            user_id,
            character=character,
            settings=settings,
            topic=" ".join([topic, text, *key_words]).strip(),
            now=utcnow(),
            tz=self._state.settings.laoshi_tz,
        )
        memories, mistakes = await prompt_materials(
            conn, user_id, self._state.embedder, f"{topic}\n{text}".strip()
        )
        if learner is None:
            mode = mode_roleplay_opening(topic=topic, scenario=scenario or {})
        else:
            mode = mode_chat(
                topic=topic,
                inline_corrections=normalize_style(character)["correction_strictness"] == "inline",
                scenario=scenario,
                can_search=can_search,
                has_images=bool(learner["images"]),
            )
        system = context.system_prompt(
            character=character,
            memories=memories,
            mistakes=mistakes,
            mode=f"{mode}\n\n{CHAT_LINE_FORMAT}",
            familiarity=settings["familiarity"],
        )
        if session["mode"] == "free":
            level = await friendship(conn, user_id, character)
            system += guidance(level, "friendly" if is_yue(character) else settings["familiarity"])
            if is_yue(character):
                cursor = await conn.execute(
                    "select state from public.exchange_year where user_id=%s", (user_id,)
                )
                world = (await cursor.fetchone() or {}).get("state", {})
                detail = world.get("profile", {}).get("detail", "normal")
                system += f"\nUse {detail} explanations when asked for help."
                if settings.get("memory_enabled") and "a01" in world.get("done", []):
                    system += "\nThe learner reached their Hangzhou apartment. Only recall this when relevant."
        if session["rolling_summary"]:
            system += f"\n\n## Earlier in this chat\n{session['rolling_summary']}"
        request: list[dict[str, Any]] = [{"role": "system", "content": system}]
        request += await _history(conn, session)
        if sources:
            request.insert(-1, {"role": "user", "content": reference_block(sources)})
        if learner is None:
            request.append({"role": "user", "content": "(The scene starts now.)"})
        return request, context

    async def _single_phrase(self, request: list[dict[str, Any]], model: str | None) -> ChatPhrase:
        system = request[0]
        content = system["content"].replace(CHAT_LINE_FORMAT, "")
        content += (
            '\n\nReturn exactly one JSON object with a nonempty "t" string containing your '
            'complete short reply. Include "en" for its English translation if it contains '
            'Mandarin, and "src" as a list of reference numbers if used. No other lines.'
        )
        # Match prior assistant examples to the single-object fallback schema.
        history = []
        for item in request[1:]:
            if item["role"] == "assistant":
                lines = (json.loads(line) for line in item["content"].split("\n"))
                text = " ".join(line["t"] for line in lines if "t" in line)
                item = {**item, "content": json.dumps({"t": text}, ensure_ascii=False)}
            history.append(item)
        raw = await self._state.llm.chat(
            [{**system, "content": content}, *history],
            model=model or None, temperature=0.3, max_tokens=MAX_TOKENS, json_mode=True,
        )
        try:
            value = parse_json_object(raw)
            phrase = _chat_phrase(value)
        except ValidationError as exc:
            raise LLMFormatError("invalid fallback phrase") from exc
        if not phrase.t.strip():
            raise LLMFormatError("empty fallback phrase")
        return phrase

    async def _phrases(
        self, request: list[dict[str, Any]], reply: Reply, model: str | None
    ) -> AsyncIterator[ChatPhrase]:
        """Checked phrases from one model call. The closing line lands in ``reply.done``."""
        objects = ObjectStream()
        chars = parsed = emitted = 0
        async for delta in self._state.llm.stream(
            request, model=model or None, max_tokens=MAX_TOKENS
        ):
            chars += len(delta)
            for value in objects.feed(delta):
                parsed += 1
                try:
                    if value.get("done") is True and "t" not in value:
                        reply.done = ChatDone.model_validate(value)
                        continue
                    phrase = _chat_phrase(value)
                except ValidationError as e:
                    log.warning("dropped a malformed chat line: %s", e.errors()[0]["type"])
                    continue
                if phrase.t.strip() and emitted < MAX_PHRASES:
                    emitted += 1
                    yield phrase
        if not emitted:
            log.info("Unusable chat stream: %d characters, %d JSON objects", chars, parsed)

    async def _show(
        self,
        user_id: str,
        session_id: str,
        turn_id: UUID,
        reply: Reply,
        phrase: ChatPhrase,
        context: PromptContext,
        sources: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Store one phrase, then return the bubble it belongs to."""
        text = phrase.t.strip()
        # Bubbles only move forward. Text that is already visible never changes.
        part = max([phrase.b - 1, *reply.bubbles])
        current = reply.bubbles.get(part) or {
            "text": "", "tokens": [], "extra": {"type": "chat_reply", "phrases": []}
        }
        joined = join_phrases(current["text"], text)
        spaced = len(joined) > len(current["text"]) + len(text)
        phrases = [
            *current["extra"]["phrases"],
            {"text": text, "en": phrase.en.strip() if CJK_CHAR.search(text) else ""},
        ]
        extra = {**current["extra"], "phrases": phrases}
        cited = [source for source in sources if source["n"] in phrase.src]
        if cited:
            by_url = {
                source["url"]: {key: source[key] for key in ("title", "url", "site")}
                for source in cited
            }
            by_url.update({source["url"]: source for source in extra.get("sources", [])})
            extra["sources"] = list(by_url.values())
        translation = (
            " ".join(p["en"] or p["text"] for p in phrases)
            if any(p["en"] for p in phrases)
            else None
        )
        async with self._state.db.pool.connection() as conn:
            tokens = await segment_with_status(
                conn, user_id, text, context.target_ids, context.known_ids
            )
            seen = len(reply.tokens)
            reply.tokens += tokens
            for index in validate(reply.tokens, context.ratio).extra_indexes:
                if index >= seen:
                    reply.tokens[index]["over_allowance"] = True
            gap = [{"text": " ", "lang": "space", "kind": "space"}] if spaced else []
            cur = await conn.execute(
                "insert into public.messages "
                "(user_id, session_id, role, text, translation, tokens, extra, turn_id, part) "
                "values (%s, %s, 'assistant', %s, %s, %s::jsonb, %s::jsonb, %s, %s) "
                "on conflict (turn_id, role, part) where turn_id is not null do update set "
                "text = excluded.text, translation = excluded.translation, "
                "tokens = excluded.tokens, extra = excluded.extra "
                f"returning {MESSAGE_COLUMNS}",
                (
                    user_id,
                    session_id,
                    joined,
                    translation,
                    json.dumps([*current["tokens"], *gap, *tokens], ensure_ascii=False),
                    json.dumps(extra, ensure_ascii=False),
                    turn_id,
                    part,
                ),
            )
            row = await cur.fetchone()
        reply.phrases += 1
        reply.bubbles[part] = {**message_public(row), "images": []}
        return reply.bubbles[part]

    async def _annotate(
        self,
        conn: AsyncConnection,
        user_id: str,
        session_id: str,
        learner: dict[str, Any],
        done: ChatDone,
        character: dict[str, Any],
        *,
        casual: bool = False,
    ) -> None:
        """Attach corrections and tips to the learner's own message, and note the evidence."""
        corrections: list[dict[str, Any]] = []
        tips: list[dict[str, Any]] = []
        if normalize_style(character)["correction_strictness"] == "inline":
            corrections = [
                c
                for c in guard_corrections(done.corrections[:2], learner["text"])
                if c["original"] and CJK_CHAR.search(c["corrected"])
            ]
            if casual:
                corrections = corrections[:1]
            else:
                tips = [tip.model_dump() for tip in done.tips[:1] if CJK_CHAR.search(tip.text)]
        await conn.execute(
            "update public.messages set extra = extra || %s::jsonb where id = %s",
            (
                json.dumps({"corrections": corrections, "tips": tips}, ensure_ascii=False),
                learner["id"],
            ),
        )
        cur = await conn.execute(
            "select distinct uw.word_id, w.hanzi from public.messages m "
            "cross join lateral jsonb_array_elements(m.tokens) t "
            "join public.user_words uw on uw.word_id = (t ->> 'word_id')::bigint "
            "  and uw.user_id = m.user_id "
            "join public.words w on w.id = uw.word_id where m.id = %s",
            (learner["id"],),
        )
        wrong = "".join(c["original"] for c in corrections)
        for word in await cur.fetchall():
            # Evidence only. Chat never creates a rating.
            await record_evidence(
                conn,
                user_id,
                Evidence(
                    skill="production",
                    source="chat",
                    result="partial" if word["hanzi"] in wrong else "success",
                    word_id=word["word_id"],
                    session_id=session_id,
                ),
            )

    async def _after(
        self, user_id: str, session_id: str, turn_id: UUID, turn: LiveTurn
    ) -> None:
        """Work that continues after the learner can already send again."""
        async with self._state.db.pool.connection() as conn:
            session = await get_session(conn, user_id, session_id)
            if session is None:
                return
            model = settings_from_profile(await get_profile(conn, user_id))["llm_model"] or None
            cur = await conn.execute(
                "select m.text, array_agg(distinct (t ->> 'word_id')::bigint) as ids "
                "from public.messages m cross join lateral jsonb_array_elements(m.tokens) t "
                "where m.turn_id = %s and t ->> 'word_id' is not null "
                "and not (t ->> 'known')::boolean group by m.id, m.text",
                (turn_id,),
            )
            for row in await cur.fetchall():
                await note_words(
                    conn, user_id, row["ids"], session_id=session_id, context=row["text"]
                )
        if not session["title"]:
            title = await self._title(session_id, model)
            if title:
                await turn.emit({"type": "title", "title": title})
        await turn.finish()
        await self._summarize(session, model)

    async def _title(self, session_id: str, model: str | None) -> str:
        async with self._state.db.pool.connection() as conn:
            cur = await conn.execute(
                "select role, text from public.messages where session_id = %s and text <> '' "
                "order by id limit 4",
                (session_id,),
            )
            rows = await cur.fetchall()
        if not rows:
            return ""
        try:
            with purpose("title"):
                value = await self._state.llm.complete_json(
                    [
                        {"role": "system", "content": mode_chat_title()},
                        {
                            "role": "user",
                            "content": "\n".join(f"{r['role']}: {r['text'][:600]}" for r in rows),
                        },
                    ],
                    ChatTitle,
                    temperature=0.4,
                    max_tokens=40,
                    model=model,
                )
            title = sanitize_title(value.title)
        except (LLMError, BudgetExceeded):
            title = sanitize_title(rows[0]["text"])
        async with self._state.db.pool.connection() as conn:
            await conn.execute(
                "update public.sessions set title = %s where id = %s and title is null",
                (title or None, session_id),
            )
        return title

    async def _summarize(self, session: dict[str, Any], model: str | None) -> None:
        """Fold older messages into the rolling summary once a chat gets long."""
        async with self._state.db.pool.connection() as conn:
            cur = await conn.execute(
                "select id, role, text from public.messages where session_id = %s and id > %s "
                "and not memory_excluded and text <> '' order by id",
                (session["id"], session["rolling_summary_until"]),
            )
            rows = await cur.fetchall()
        if len(rows) < SUMMARIZE_AFTER:
            return
        chunk: list[dict[str, Any]] = []
        size = 0
        for row in rows[:-KEEP_VERBATIM]:
            size += len(row["text"])
            if chunk and size > HISTORY_CHARS:
                break
            chunk.append(row)
        lines = "\n".join(
            f"{'learner' if r['role'] == 'user' else 'teacher'}: {r['text']}" for r in chunk
        )
        with purpose("summary"):
            value = await self._state.llm.complete_json(
                [
                    {"role": "system", "content": mode_rolling_summary()},
                    {
                        "role": "user",
                        "content": f"Old notes:\n{session['rolling_summary'] or '(none)'}\n\n"
                        f"New messages:\n{lines}",
                    },
                ],
                RollingSummary,
                temperature=0.3,
                max_tokens=500,
                model=model,
            )
        async with self._state.db.pool.connection() as conn:
            # The epoch check drops notes written while the learner was forgetting something.
            await conn.execute(
                "update public.sessions set rolling_summary = %s, rolling_summary_until = %s "
                "where id = %s and memory_epoch = %s and rolling_summary_until = %s",
                (
                    value.summary,
                    chunk[-1]["id"],
                    session["id"],
                    session["memory_epoch"],
                    session["rolling_summary_until"],
                ),
            )
