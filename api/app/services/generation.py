"""Run an LLM JSON request and enforce the code-switching budget, regenerating once."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, TypeVar

from psycopg import AsyncConnection
from pydantic import BaseModel

from app.services.codeswitch import CodeSwitchResult, regeneration_feedback, validate
from app.services.context import PromptContext
from app.services.llm import LLMClient
from app.services.store import segment_with_status

_T = TypeVar("_T", bound=BaseModel)


async def complete_validated(
    *,
    llm: LLMClient,
    conn: AsyncConnection,
    user_id: str,
    context: PromptContext,
    schema: type[_T],
    messages: list[dict[str, Any]],
    get_text: Callable[[_T], str],
    temperature: float = 0.7,
    max_tokens: int = 700,
    model: str | None = None,
) -> tuple[_T, list[dict[str, Any]], CodeSwitchResult]:
    """Ask for structured JSON, tokenize its text, regenerate once if over budget.

    On the second violation the reply is kept and the over-budget tokens are
    flagged `over_allowance` so the UI can mark them as new.
    """
    value, token_lists, results = await complete_validated_many(
        llm=llm,
        conn=conn,
        user_id=user_id,
        context=context,
        schema=schema,
        messages=messages,
        get_texts=lambda v: [get_text(v)],
        temperature=temperature,
        max_tokens=max_tokens,
        model=model,
    )
    return value, token_lists[0], results[0]


async def complete_validated_many(
    *,
    llm: LLMClient,
    conn: AsyncConnection,
    user_id: str,
    context: PromptContext,
    schema: type[_T],
    messages: list[dict[str, Any]],
    get_texts: Callable[[_T], list[str]],
    temperature: float = 0.7,
    max_tokens: int = 700,
    model: str | None = None,
) -> tuple[_T, list[list[dict[str, Any]]], list[CodeSwitchResult]]:
    """Like complete_validated, for responses with several character lines."""
    value = await llm.complete_json(
        messages, schema, temperature=temperature, max_tokens=max_tokens, model=model
    )
    token_lists, results = await _validate_texts(
        conn, user_id, context, get_texts(value)
    )
    if all(result.passed for result in results):
        return value, token_lists, results

    problems = "; ".join(
        f"part {i + 1} used {result.unknown_count} unknown Chinese words "
        f"(allowance {result.allowance})"
        for i, result in enumerate(results)
        if not result.passed
    )
    retry_messages = [
        *messages,
        {"role": "assistant", "content": json.dumps(value.model_dump(), ensure_ascii=False)},
        {
            "role": "user",
            "content": (
                "Some parts exceeded the unknown-word allowance: "
                f"{problems}. Rewrite the whole response, keep every field, and use fewer new "
                "Chinese words. Use hanzi for known and target words, English for anything else."
            ),
        },
    ]
    value = await llm.complete_json(
        retry_messages, schema, temperature=temperature, max_tokens=max_tokens, model=model
    )
    token_lists, results = await _validate_texts(
        conn, user_id, context, get_texts(value)
    )
    for tokens, result in zip(token_lists, results):
        if not result.passed:
            for index in result.extra_indexes:
                tokens[index]["over_allowance"] = True
    return value, token_lists, results


async def _validate_texts(
    conn: AsyncConnection, user_id: str, context: PromptContext, texts: list[str]
) -> tuple[list[list[dict[str, Any]]], list[CodeSwitchResult]]:
    token_lists: list[list[dict[str, Any]]] = []
    results: list[CodeSwitchResult] = []
    for text in texts:
        tokens = await segment_with_status(
            conn, user_id, text, target_ids=context.target_ids, known_ids=context.known_ids
        )
        token_lists.append(tokens)
        results.append(validate(tokens, context.ratio))
    return token_lists, results
