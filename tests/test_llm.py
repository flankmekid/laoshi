"""Provider adapter, pricing and prompt assembly."""

import asyncio
import json
from datetime import datetime

import httpx
import pytest

from app.llm.factory import (UnconfiguredProvider, build_provider, deepseek_is_peak,
                             deepseek_price)
from app.llm.openai_compat import OpenAICompatProvider
from app.tutor import prompt


def test_peak_hours():
    assert deepseek_is_peak(datetime(2026, 11, 9, 2, 0))       # Monday 02:00 UTC
    assert deepseek_is_peak(datetime(2026, 11, 9, 9, 59))
    assert not deepseek_is_peak(datetime(2026, 11, 9, 4, 0))
    assert not deepseek_is_peak(datetime(2026, 11, 9, 12, 0))
    assert not deepseek_is_peak(datetime(2026, 11, 8, 2, 0))   # Sunday


def test_price():
    peak, off = datetime(2026, 11, 9, 2), datetime(2026, 11, 9, 12)
    # 1M uncached in + 1M cached in + 1M out on flash at peak = 0.30 + 0.006 + 1.20
    assert deepseek_price("deepseek-flash", 10**6, 10**6, 10**6, peak) == pytest.approx(1.506)
    assert deepseek_price("deepseek-flash", 10**6, 10**6, 10**6, off) == pytest.approx(0.753)
    assert deepseek_price("deepseek-v4-pro", 0, 0, 10**6, peak) == pytest.approx(3.96)


def test_factory():
    assert isinstance(build_provider({}), UnconfiguredProvider)
    p = build_provider({"DEEPSEEK_API_KEY": "sk-test"})
    assert p.name == "deepseek" and p.default_model == "deepseek-flash"
    assert build_provider({"LLM_PROVIDER": "deepseek", "LLM_API_KEY": "k",
                           "LLM_MODEL": "deepseek-v4-pro"}).default_model == "deepseek-v4-pro"
    assert isinstance(build_provider({"LLM_PROVIDER": "openai_compatible"}), UnconfiguredProvider)
    assert isinstance(build_provider({"LLM_PROVIDER": "nope"}), UnconfiguredProvider)


def test_openai_compat_request_and_usage():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={
            "model": "deepseek-flash",
            "choices": [{"message": {"role": "assistant", "content": '{"reply_hanzi":"好"}'},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 50,
                      "prompt_cache_hit_tokens": 800, "prompt_cache_miss_tokens": 200},
        })

    p = OpenAICompatProvider(name="deepseek", base_url="https://api.deepseek.com", api_key="sk-x",
                             default_model="deepseek-flash", price=deepseek_price,
                             extra_body={"thinking": {"type": "disabled"}},
                             transport=httpx.MockTransport(handler))
    r = asyncio.run(p.chat([{"role": "user", "content": "hi"}]))
    assert seen["url"] == "https://api.deepseek.com/chat/completions"
    assert seen["auth"] == "Bearer sk-x"
    assert seen["body"]["model"] == "deepseek-flash"
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert seen["body"]["thinking"] == {"type": "disabled"}
    assert (r.input_tokens, r.cached_tokens, r.output_tokens) == (1000, 800, 50)
    assert r.cost_usd > 0


def test_openai_compat_http_error():
    from app.llm.base import LLMError

    p = OpenAICompatProvider(name="x", base_url="https://h", api_key="k", default_model="m",
                             transport=httpx.MockTransport(lambda r: httpx.Response(401, text="bad key")))
    with pytest.raises(LLMError, match="401"):
        asyncio.run(p.chat([]))


def test_prompt_order_for_caching():
    sys1 = prompt.system_message(1, "free", None)
    sys2 = prompt.system_message(1, "free", None)
    assert sys1 == sys2  # stable within a session
    assert sys1["content"].startswith(prompt.RULES)
    assert "json" in sys1["content"].lower()  # DeepSeek JSON mode requirement
    sc = prompt.system_message(2, "scenario", "order_food")["content"]
    assert sc.startswith(prompt.RULES) and "waiter" in sc
    last = prompt.user_message("我喜欢喝茶", [("茶", "chá", "tea")])
    assert last["content"].endswith("David: 我喜欢喝茶")
    assert "茶 (chá, tea)" in last["content"]


def test_history_window_moves_in_steps():
    assert prompt.history_window(10) == 0
    assert prompt.history_window(30) == 0
    # The start index stays put for 10 turns at a time (so the cache prefix is reused),
    # and at least `keep` turns are always included.
    assert {prompt.history_window(n) for n in range(31, 40)} == {10}
    assert {prompt.history_window(n) for n in range(40, 50)} == {20}
    assert all(n - prompt.history_window(n) >= 20 for n in range(31, 200))
