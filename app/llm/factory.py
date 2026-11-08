"""Build the configured LLM provider.

Environment:
  LLM_PROVIDER   deepseek (default) | openai_compatible
  LLM_API_KEY    API key (DEEPSEEK_API_KEY is also accepted for deepseek)
  LLM_BASE_URL   override the base URL (required for openai_compatible)
  LLM_MODEL      override the default model (required for openai_compatible)
  LLM_VISION_MODEL  model used for PDF import (deepseek: deepseek-flash)
The model can also be changed at runtime on the Settings page.
"""

import os
from datetime import datetime

from app.llm.base import LLMError, LLMProvider, LLMResponse, Message
from app.llm.openai_compat import OpenAICompatProvider

# Verified 2026-11-08 against https://api-docs.deepseek.com/quick_start/pricing
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_DEFAULT_MODEL = "deepseek-flash"
# USD per 1M tokens at peak: (cache hit, cache miss, output). Off-peak is half.
DEEPSEEK_PRICES = {
    "deepseek-flash": (0.006, 0.30, 1.20),
    "deepseek-v4-pro": (0.044, 1.32, 3.96),
}


def deepseek_is_peak(when: datetime) -> bool:
    """Peak: 01:00-04:00 and 06:00-10:00 UTC, Monday-Friday (Chinese holidays ignored,
    so the estimate errs high on those days)."""
    if when.weekday() >= 5:
        return False
    return 1 <= when.hour < 4 or 6 <= when.hour < 10


def deepseek_price(model: str, uncached: int, cached: int, output: int, when: datetime) -> float:
    hit, miss, out = DEEPSEEK_PRICES.get(model, DEEPSEEK_PRICES["deepseek-flash"])
    factor = 1.0 if deepseek_is_peak(when) else 0.5
    return factor * (cached * hit + uncached * miss + output * out) / 1_000_000


class UnconfiguredProvider:
    """Used when no API key is set: every call fails with a clear message."""

    def __init__(self, reason: str):
        self.name = "unconfigured"
        self.default_model = ""
        self._reason = reason

    async def chat(self, messages: list[Message], **_kw) -> LLMResponse:
        raise LLMError(self._reason)

    async def aclose(self) -> None:
        pass


def build_provider(env: dict[str, str] | None = None) -> LLMProvider:
    env = dict(os.environ) if env is None else env
    kind = (env.get("LLM_PROVIDER") or "deepseek").strip().lower()

    if kind == "deepseek":
        key = env.get("LLM_API_KEY") or env.get("DEEPSEEK_API_KEY") or ""
        if not key:
            return UnconfiguredProvider("No API key: set DEEPSEEK_API_KEY in .env")
        return OpenAICompatProvider(
            name="deepseek",
            base_url=env.get("LLM_BASE_URL") or DEEPSEEK_BASE_URL,
            api_key=key,
            default_model=env.get("LLM_MODEL") or DEEPSEEK_DEFAULT_MODEL,
            price=deepseek_price,
            # Non-thinking mode: thinking is the API default and adds seconds of latency.
            extra_body={"thinking": {"type": "disabled"}},
            # deepseek-flash accepts images; deepseek-v4-pro does not.
            vision_model=env.get("LLM_VISION_MODEL") or DEEPSEEK_DEFAULT_MODEL,
        )

    if kind == "openai_compatible":
        missing = [k for k in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY") if not env.get(k)]
        if missing:
            return UnconfiguredProvider(f"openai_compatible provider needs {', '.join(missing)}")
        return OpenAICompatProvider(name="openai_compatible", base_url=env["LLM_BASE_URL"],
                                    api_key=env["LLM_API_KEY"], default_model=env["LLM_MODEL"],
                                    vision_model=env.get("LLM_VISION_MODEL", ""))

    return UnconfiguredProvider(f"Unknown LLM_PROVIDER '{kind}'")
