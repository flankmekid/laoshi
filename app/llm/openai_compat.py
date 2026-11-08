"""Client for OpenAI-compatible /chat/completions APIs (DeepSeek and others), on httpx."""

import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx

from app.llm.base import LLMError, LLMResponse, Message

log = logging.getLogger("laoshi.llm")

# (model, input_uncached, input_cached, output, when) -> USD
PriceFn = Callable[[str, int, int, int, datetime], float]


class OpenAICompatProvider:
    def __init__(self, *, name: str, base_url: str, api_key: str, default_model: str,
                 price: PriceFn | None = None, extra_body: dict[str, Any] | None = None,
                 timeout: float = 60.0, transport: httpx.AsyncBaseTransport | None = None,
                 vision_model: str = ""):
        self.name = name
        self.default_model = default_model
        self.vision_model = vision_model  # model that accepts images (PDF import)
        self._price = price
        self._extra = extra_body or {}
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def chat(self, messages: list[Message], *, model: str | None = None,
                   json_mode: bool = True, max_tokens: int = 1024) -> LLMResponse:
        model = model or self.default_model
        body: dict[str, Any] = {"model": model, "messages": messages,
                                "max_tokens": max_tokens, "stream": False, **self._extra}
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        t0 = time.perf_counter()
        try:
            r = await self._client.post("/chat/completions", json=body)
        except httpx.HTTPError as e:
            raise LLMError(f"{self.name}: request failed ({type(e).__name__})") from e
        if r.status_code >= 400:
            detail = r.text[:300]
            raise LLMError(f"{self.name}: HTTP {r.status_code}: {detail}")
        try:
            data = r.json()
            choice = data["choices"][0]
            text = choice["message"].get("content") or ""
        except (ValueError, KeyError, IndexError) as e:
            raise LLMError(f"{self.name}: unexpected response shape") from e

        usage = data.get("usage") or {}
        prompt = int(usage.get("prompt_tokens") or 0)
        cached = int(usage.get("prompt_cache_hit_tokens")
                     or (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
        output = int(usage.get("completion_tokens") or 0)
        cost = self._price(model, prompt - cached, cached, output, datetime.now(UTC)) if self._price else 0.0
        log.info("llm %s model=%s in=%d cached=%d out=%d finish=%s %.0fms", self.name, model,
                 prompt, cached, output, choice.get("finish_reason"), (time.perf_counter() - t0) * 1000)
        return LLMResponse(text=text, model=data.get("model") or model, input_tokens=prompt,
                           cached_tokens=cached, output_tokens=output, cost_usd=cost)
