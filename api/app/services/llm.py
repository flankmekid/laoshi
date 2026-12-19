"""OpenAI-compatible chat client (DeepSeek, Qwen vision) with JSON validation."""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError
from pydantic import BaseModel as _BaseModel

from app.services.usage import Meter, Reservation, actual_cost, worst_case
from app.timeutil import utcnow

log = logging.getLogger("laoshi.llm")

_T = TypeVar("_T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


class LLMFormatError(LLMError):
    pass


class ProviderHTTPError(LLMError):
    def __init__(self, status: int) -> None:
        self.status = status
        super().__init__(f"Model provider returned HTTP {status}")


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
        meter: Meter | None = None,
    ) -> None:
        self.name = name
        self.meter = meter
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

    def _body(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None,
        temperature: float,
        max_tokens: int,
        stream: bool,
    ) -> dict[str, Any]:
        return {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
            **self._extra,
        }

    async def _reserve(self, body: dict[str, Any]) -> Reservation | None:
        if self.meter is None:
            return None
        amount = worst_case(
            self.meter.price(body["model"]), body["messages"], body["max_tokens"]
        )
        return await self.meter.reserve(provider=self.name, model=body["model"], amount=amount)

    async def _settle(
        self, reservation: Reservation | None, model: str, usage: dict[str, Any] | None
    ) -> None:
        """Settle real usage. Without a usage report the worst case stands."""
        if reservation is None or self.meter is None:
            return
        actual = (
            actual_cost(self.meter.price(model), usage, utcnow()) if usage else reservation.amount
        )
        await self.meter.settle(reservation, actual, usage or {"usage": "unknown"})

    async def _refund(self, reservation: Reservation | None, reason: str) -> None:
        if reservation is not None and self.meter is not None:
            await self.meter.settle(reservation, Decimal(0), {"rejected": reason})

    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 700,
        json_mode: bool = True,
    ) -> str:
        body = self._body(
            messages, model=model, temperature=temperature, max_tokens=max_tokens, stream=False
        )
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        reservation = await self._reserve(body)
        started = time.perf_counter()
        response = await self._post(body, reservation)
        if (
            response.status_code == 400
            and json_mode
            and "response_format" in response.text.lower()
        ):
            # Some OpenAI-compatible vision endpoints reject response_format.
            body.pop("response_format", None)
            response = await self._post(body, reservation)
        if response.status_code >= 400:
            await self._refund(reservation, f"HTTP {response.status_code}")
            raise LLMError(f"{self.name}: HTTP {response.status_code}: {response.text[:300]}")
        try:
            data = response.json()
            text = data["choices"][0]["message"].get("content") or ""
        except (ValueError, KeyError, IndexError, TypeError) as e:
            await self._settle(reservation, body["model"], None)
            raise LLMError(f"{self.name}: unexpected response shape") from e
        usage = data.get("usage") or {}
        await self._settle(reservation, body["model"], usage)
        log.info(
            "llm %s model=%s in=%s out=%s %.0fms",
            self.name,
            data.get("model") or body["model"],
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            (time.perf_counter() - started) * 1000,
        )
        return text

    async def _post(
        self, body: dict[str, Any], reservation: Reservation | None
    ) -> httpx.Response:
        try:
            return await self._client.post("/chat/completions", json=body)
        except httpx.HTTPError as e:
            await self._settle(reservation, body["model"], None)
            raise LLMError(f"{self.name}: request failed ({type(e).__name__})") from e

    async def stream(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 900,
    ) -> AsyncIterator[str]:
        """Yield text deltas. The reservation settles even when the caller stops early."""
        body = self._body(
            messages, model=model, temperature=temperature, max_tokens=max_tokens, stream=True
        )
        body["stream_options"] = {"include_usage": True}
        reservation = await self._reserve(body)
        usage: dict[str, Any] | None = None
        rejected = False
        try:
            async with self._client.stream("POST", "/chat/completions", json=body) as response:
                if response.status_code >= 400:
                    rejected = True
                    raise ProviderHTTPError(response.status_code)
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload)
                    except json.JSONDecodeError as e:
                        raise LLMError(f"{self.name}: broken stream") from e
                    usage = chunk.get("usage") or usage
                    for choice in chunk.get("choices") or []:
                        delta = (choice.get("delta") or {}).get("content")
                        if delta:
                            yield delta
        except httpx.HTTPError as e:
            raise LLMError(f"{self.name}: stream failed ({type(e).__name__})") from e
        finally:
            if rejected:
                await self._refund(reservation, "HTTP error")
            else:
                await self._settle(reservation, body["model"], usage)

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
