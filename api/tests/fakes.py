"""A scripted stand-in for the model provider, speaking its HTTP format."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

import httpx

USAGE = {"prompt_tokens": 1000, "completion_tokens": 100}


def phrase(text: str, en: str = "", bubble: int = 1, **extra: Any) -> str:
    return json.dumps({"b": bubble, "t": text, "en": en, **extra}, ensure_ascii=False)


def closing(expression: str = "neutral", corrections: list | None = None, tips: list | None = None) -> str:
    return json.dumps(
        {
            "done": True,
            "expression": expression,
            "corrections": corrections or [],
            "tips": tips or [],
        },
        ensure_ascii=False,
    )


class FakeModel:
    """``stream`` answers chat turns. ``reply`` answers JSON calls from their system prompt."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.stream: Callable[[dict], list[str | Exception]] = lambda body: [
            phrase("你好！", "Hi!"),
            closing(),
        ]
        self.reply: Callable[[str, dict], dict] = lambda system, body: {"title": "A short chat"}
        self.delay = 0.0
        self.search_results: list[dict[str, Any]] = []
        self.queries: list[str] = []

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._handle)

    async def _handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path.endswith("/tools/search"):
            self.queries.append(body["query"])
            return httpx.Response(200, json={"results": self.search_results})
        self.requests.append(body)
        if not body["stream"]:
            if self.delay:
                await asyncio.sleep(self.delay)
            answer = self.reply(body["messages"][0]["content"], body)
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(answer, ensure_ascii=False)}}
                    ],
                    "usage": USAGE,
                },
            )
        lines = self.stream(body)

        async def chunks():
            for line in lines:
                if isinstance(line, Exception):
                    raise line
                # Split inside a line, the way a provider does.
                text = line + "\n"
                for part in (text[: len(text) // 2], text[len(text) // 2 :]):
                    await asyncio.sleep(self.delay)
                    event = {"choices": [{"delta": {"content": part}}]}
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode()
            yield f"data: {json.dumps({'choices': [], 'usage': USAGE})}\n\n".encode()
            yield b"data: [DONE]\n\n"

        return httpx.Response(200, content=chunks())

    def chats(self) -> list[dict[str, Any]]:
        return [body for body in self.requests if body["stream"]]
