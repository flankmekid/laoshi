"""The LLM JSON contract: validation and the one-retry rule."""

import asyncio
import json

import pytest

from app.tutor.contract import ContractError, TutorReply, parse_reply
from app.tutor.service import TutorError, ask_json
from tests.fakes import FakeLLM, LLMError, reply

PLAN_EXAMPLE = {
    "reply_hanzi": "你今天做了什么?",
    "reply_pinyin": "nǐ jīntiān zuò le shénme?",
    "reply_english": "What did you do today?",
    "corrections": [{"said": "我昨天去学校了明天", "better": "我明天去学校",
                     "why": "Time words come before the verb."}],
    "new_words": [{"hanzi": "做", "pinyin": "zuò", "english": "to do"}],
}


def test_plan_example_is_valid():
    r = parse_reply(json.dumps(PLAN_EXAMPLE, ensure_ascii=False))
    assert r.reply_hanzi == "你今天做了什么?"
    assert r.corrections[0].better == "我明天去学校"
    assert r.new_words[0].pinyin == "zuò"


def test_code_fence_and_surrounding_text_are_tolerated():
    text = "```json\n" + json.dumps(PLAN_EXAMPLE, ensure_ascii=False) + "\n```"
    assert parse_reply(text).reply_english == "What did you do today?"


def test_optional_fields_default():
    r = parse_reply('{"reply_hanzi": "好的"}')
    assert (r.reply_pinyin, r.corrections, r.new_words) == ("", [], [])


@pytest.mark.parametrize("text,needle", [
    ("", "empty"),
    ("   ", "empty"),
    ("sorry, I can't", "no JSON"),
    ('{"reply_hanzi": "好", ', "no JSON"),
    ('{"reply_hanzi": "好" "x"}', "invalid JSON"),
    ('{"reply_english": "hi"}', "reply_hanzi"),
    ('{"reply_hanzi": ""}', "reply_hanzi"),
    ('{"reply_hanzi": "hello there"}', "Chinese"),
    ('{"reply_hanzi": "好", "corrections": [{"said": "", "better": "x"}]}', "corrections"),
    ('{"reply_hanzi": "好", "corrections": "none"}', "corrections"),
])
def test_invalid_outputs_raise(text, needle):
    with pytest.raises(ContractError, match=needle):
        parse_reply(text)


def test_corrections_capped_at_two():
    c = [{"said": f"错{i}", "better": f"对{i}", "why": ""} for i in range(4)]
    r = parse_reply(json.dumps({"reply_hanzi": "好", "corrections": c}, ensure_ascii=False))
    assert len(r.corrections) == 2


def test_bad_new_words_are_dropped_not_fatal():
    nw = [{"hanzi": "做", "pinyin": "zuò", "english": "do"}, {"hanzi": "abc"}, "茶", {"pinyin": "x"}]
    r = parse_reply(json.dumps({"reply_hanzi": "好", "new_words": nw}, ensure_ascii=False))
    assert [w.hanzi for w in r.new_words] == ["做"]


def test_history_json_roundtrip():
    r = TutorReply.model_validate(PLAN_EXAMPLE)
    assert parse_reply(r.to_history_json()) == r


def run(llm):
    responses = []
    result = asyncio.run(ask_json(llm, [{"role": "user", "content": "hi"}], None, parse_reply, responses))
    return result, responses


def test_retry_once_then_succeed():
    llm = FakeLLM("not json at all", reply())
    result, responses = run(llm)
    assert result.reply_hanzi.startswith("你好")
    assert len(responses) == 2
    # The retry tells the model what was wrong.
    assert "not valid" in llm.calls[1]["messages"][-1]["content"]


def test_two_failures_raise():
    llm = FakeLLM("nope", '{"reply_english": "still no hanzi"}')
    responses = []
    with pytest.raises(TutorError, match="JSON format"):
        asyncio.run(ask_json(llm, [], None, parse_reply, responses))
    assert len(responses) == 2  # both calls are still logged for cost
    assert len(llm.calls) == 2


def test_blank_content_is_retried():
    llm = FakeLLM("   ", reply())
    result, responses = run(llm)
    assert len(llm.calls) == 2 and result.reply_hanzi


def test_provider_error_then_success():
    llm = FakeLLM(LLMError("HTTP 503"), reply())
    result, responses = run(llm)
    assert len(responses) == 1 and result.reply_hanzi


def test_provider_error_twice():
    with pytest.raises(TutorError, match="503"):
        run(FakeLLM(LLMError("HTTP 503")))
