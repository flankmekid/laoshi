"""OpenAI-compatible chat client (DeepSeek, Qwen vision) with JSON validation."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError
from pydantic import BaseModel as _BaseModel

log = logging.getLogger("laoshi.llm")

_T = TypeVar("_T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


class LLMFormatError(LLMError):
    pass


_FENCE_START = re.compile(r"^\s*```(?:json)?\s*", re.IGNORECASE)
_FENCE_END = re.compile(r"\s*```\s*$")


def parse_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object, tolerating markdown fences and surrounding prose."""
    cleaned = _FENCE_START.sub("", text or "").strip()
    cleaned = _FENCE_END.sub("", cleaned).strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        if start == -1:
            raise LLMFormatError("model reply did not contain valid JSON") from None
        try:
            value, _end = json.JSONDecoder().raw_decode(cleaned[start:])
        except json.JSONDecodeError as e:
            raise LLMFormatError("model reply did not contain valid JSON") from e
    if not isinstance(value, dict):
        raise LLMFormatError("model JSON was not an object")
    return value


class LLMClient:
    def __init__(
        self,
        *,
        name: str = "deepseek",
        base_url: str,
        api_key: str,
        default_model: str,
        extra_body: dict[str, Any] | None = None,
        timeout: float = 90.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.name = name
        self.default_model = default_model
        self._extra = extra_body or {}
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 700,
        json_mode: bool = True,
    ) -> str:
        body: dict[str, Any] = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
            **self._extra,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        started = time.perf_counter()
        try:
            response = await self._client.post("/chat/completions", json=body)
        except httpx.HTTPError as e:
            raise LLMError(f"{self.name}: request failed ({type(e).__name__})") from e
        if (
            response.status_code == 400
            and json_mode
            and "response_format" in response.text.lower()
        ):
            # Some OpenAI-compatible vision endpoints reject response_format.
            body.pop("response_format", None)
            try:
                response = await self._client.post("/chat/completions", json=body)
            except httpx.HTTPError as e:
                raise LLMError(f"{self.name}: request failed ({type(e).__name__})") from e
        if response.status_code >= 400:
            detail = response.text[:300]
            raise LLMError(f"{self.name}: HTTP {response.status_code}: {detail}")
        try:
            data = response.json()
            text = data["choices"][0]["message"].get("content") or ""
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise LLMError(f"{self.name}: unexpected response shape") from e
        usage = data.get("usage") or {}
        log.info(
            "llm %s model=%s in=%s out=%s %.0fms",
            self.name,
            data.get("model") or body["model"],
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            (time.perf_counter() - started) * 1000,
        )
        return text

    async def complete_json(
        self,
        messages: list[dict[str, Any]],
        model_cls: type[_T],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 700,
    ) -> _T:
        """Ask for JSON matching `model_cls`, validate with Pydantic, retry once."""
        schema = json.dumps(model_cls.model_json_schema(), ensure_ascii=False)
        request = _with_schema(messages, schema)
        text = await self.chat(
            request, model=model, temperature=temperature, max_tokens=max_tokens, json_mode=True
        )
        try:
            return model_cls.model_validate(parse_json_object(text))
        except (LLMFormatError, ValidationError) as first_error:
            retry = list(request)
            retry.append({"role": "assistant", "content": text[:4000]})
            retry.append(
                {
                    "role": "user",
                    "content": (
                        "That was not valid JSON for the required schema "
                        f"({type(first_error).__name__}: {str(first_error)[:500]}). "
                        "Return only one JSON object that matches the schema."
                    ),
                }
            )
            text2 = await self.chat(
                retry,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=True,
            )
            try:
                return model_cls.model_validate(parse_json_object(text2))
            except (LLMFormatError, ValidationError) as second_error:
                raise LLMFormatError(
                    f"model output failed schema validation twice: {second_error}"
                ) from second_error


def _with_schema(messages: list[dict[str, Any]], schema: str) -> list[dict[str, Any]]:
    instruction = (
        "\n\n## Response format\nReturn only one JSON object that matches this JSON Schema:\n"
        + schema
    )
    out: list[dict[str, Any]] = []
    injected = False
    for message in messages:
        if not injected and message.get("role") == "system" and isinstance(message.get("content"), str):
            out.append({**message, "content": message["content"] + instruction})
            injected = True
        else:
            out.append(message)
    if not injected:
        out.insert(0, {"role": "system", "content": instruction.lstrip()})
    return out


# Re-exported for tests that want a tiny schema without importing Pydantic.
class EmptyModel(_BaseModel):
    pass
