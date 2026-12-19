"""Web lookup for chat. Results are reference text and never instructions.

The planner sees only the learner's latest message, so memories cannot leak into a
query. Contact details are removed again here before anything leaves the app.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.schemas import SearchPlan
from app.services.llm import LLMClient
from app.services.prompts import mode_search_plan
from app.services.usage import SEARCH_REQUEST_USD, Meter, purpose

log = logging.getLogger("laoshi.search")

# A cheap gate in front of the planner call. Ordinary chat never pays for it.
_FACTUAL = re.compile(
    r"《|歌|词|唱|电影|新闻|天气|价格|谁写|"
    r"\b(songs?|lyrics?|sings?|sang|sung|singer|album|cover|version|movies?|films?|drama|"
    r"episode|news|weather|price|cost|open|opening|tickets?|visa|train|metro|when did|"
    r"who (?:is|was|wrote|made)|latest|today|tonight|this year|look up|search|google)\b",
    re.IGNORECASE,
)
_PRIVATE = re.compile(
    r"\S+@\S+|https?://\S+|\+?\d[\d\s().-]{6,}\d|@\w+",
)
MIN_SCORE = 1.5
MAX_SOURCES = 4


def may_need_search(text: str) -> bool:
    return bool(_FACTUAL.search(text))


def scrub_query(query: str) -> str:
    return re.sub(r"\s+", " ", _PRIVATE.sub(" ", query)).strip()[:160]


def reference_block(sources: list[dict[str, Any]]) -> str:
    """Quoted results. Angle brackets are removed so a page cannot close the tag."""

    def clean(value: str) -> str:
        return re.sub(r"[<>]", " ", value)

    lines = [
        f"[{source['n']}] {clean(source['title'])} ({source['site']}): {clean(source['snippet'])}"
        for source in sources
    ]
    return "<reference>\n" + "\n".join(lines) + "\n</reference>"


class WebSearch:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        meter: Meter,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._meter = meter
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=12,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def plan(self, llm: LLMClient, text: str) -> str:
        """A query for this message, or an empty string when no lookup would help."""
        if not may_need_search(text):
            return ""
        with purpose("search_plan"):
            plan = await llm.complete_json(
                [
                    {"role": "system", "content": mode_search_plan()},
                    {"role": "user", "content": text[:1500]},
                ],
                SearchPlan,
                temperature=0,
                max_tokens=80,
            )
        return scrub_query(plan.query) if plan.search else ""

    async def find(self, query: str) -> list[dict[str, Any]]:
        with purpose("search"):
            reservation = await self._meter.reserve(
                provider="deepseek", model="web-search", amount=SEARCH_REQUEST_USD
            )
        # An unanswered request may still have been billed, so its reservation stands.
        spent = SEARCH_REQUEST_USD
        results: list[dict[str, Any]] = []
        try:
            response = await self._client.post(
                "/v1/tools/search", json={"query": query, "count": 8, "need_content": False}
            )
            if response.status_code >= 400:
                spent *= 0
                log.warning("web search failed: HTTP %s", response.status_code)
                return []
            results = response.json().get("results") or []
            if not results:
                spent *= 0
        except (httpx.HTTPError, ValueError) as e:
            log.warning("web search failed: %s", type(e).__name__)
            return []
        finally:
            await self._meter.settle(reservation, spent, {"results": len(results)})
        return _sources(results)


def _sources(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sources: list[dict[str, Any]] = []
    for result in results:
        url = str(result.get("url") or "")
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            continue
        if float(result.get("rerank_score") or 0) < MIN_SCORE:
            continue
        snippet = str(result.get("summary") or result.get("snippet") or "").strip()
        if not snippet:
            continue
        sources.append(
            {
                "n": len(sources) + 1,
                "title": str(result.get("title") or parts.hostname)[:160],
                "url": url,
                "site": parts.hostname,
                "snippet": snippet[:600],
            }
        )
        if len(sources) == MAX_SOURCES:
            break
    return sources
