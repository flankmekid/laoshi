import json

import httpx
import pytest

from app.services.llm import LLMClient, LLMFormatError, parse_json_object
from app.schemas import IdleLineOut


def test_parse_json_object_tolerates_fences_and_prose():
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('Here you go: {"a": 2} thanks') == {"a": 2}


async def test_chat_provider_http_failure_is_safe_to_report():
    from app.services.chat import provider_failure
    from app.services.llm import ProviderHTTPError

    client = make_client(lambda _: httpx.Response(429, text="private response"))
    try:
        with pytest.raises(ProviderHTTPError) as error:
            async for _ in client.stream([{"role": "user", "content": "hi"}]):
                pytest.fail("unexpected reply")
        assert provider_failure(error.value) == "provider_limit"
        assert "private" not in str(error.value)
    finally:
        await client.aclose()


async def test_chat_accepts_phrase_with_done_flag():
    from types import SimpleNamespace
    from app.services.chat import ChatEngine, Reply

    async def stream(*args, **kwargs):
        yield '{"b":1,"t":"Hello","done":false}'
        yield '{"done":true}'

    engine = ChatEngine(SimpleNamespace(llm=SimpleNamespace(stream=stream)))
    reply = Reply()
    assert [p.t async for p in engine._phrases([], reply, None)] == ["Hello"]
    assert reply.done is not None


def test_parse_json_object_rejects_non_object():
    with pytest.raises(LLMFormatError):
        parse_json_object("[1, 2, 3]")


def test_expression_aliases_are_normalized():
    from app.schemas import ChatReply

    assert ChatReply(reply="你好", expression="gentle").expression == "gentle_disappointed"
    assert ChatReply(reply="你好", expression="Happy.").expression == "happy"


def make_client(handler):
    return LLMClient(
        base_url="https://api.example.test",
        api_key="test",
        default_model="test-model",
        extra_body={"thinking": {"type": "disabled"}},
        transport=httpx.MockTransport(handler),
    )


def completion(content: str):
    return httpx.Response(
        200,
        json={
            "model": "test-model",
            "choices": [{"message": {"content": content}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        },
    )


@pytest.mark.asyncio
async def test_complete_json_retries_once_on_bad_json():
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        if len(calls) == 1:
            return completion("not json")
        return completion('{"text": "你好", "expression": "happy"}')

    client = make_client(handler)
    result = await client.complete_json(
        [{"role": "system", "content": "rules"}, {"role": "user", "content": "go"}],
        IdleLineOut,
    )
    await client.aclose()
    assert result.text == "你好"
    assert result.expression == "happy"
    assert len(calls) == 2
    assert calls[0]["response_format"] == {"type": "json_object"}
    assert "thinking" in calls[0]


@pytest.mark.asyncio
async def test_complete_json_fails_after_two_bad_outputs():
    calls = []

    def handler(request):
        calls.append(1)
        return completion('{"expression": "happy"}')  # missing required text

    client = make_client(handler)
    with pytest.raises(LLMFormatError):
        await client.complete_json(
            [{"role": "system", "content": "rules"}, {"role": "user", "content": "go"}],
            IdleLineOut,
        )
    await client.aclose()
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_http_error_becomes_llm_error():
    def handler(request):
        return httpx.Response(500, text="boom")

    from app.services.llm import LLMError

    client = make_client(handler)
    with pytest.raises(LLMError):
        await client.chat([{"role": "user", "content": "hi"}])
    await client.aclose()
