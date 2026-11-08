"""Text chat through HTTP with a fake LLM."""

import re

from tests.fakes import reply

HX = {"HX-Request": "true"}


def start(client, **data):
    r = client.post("/chat", data={"mode": "free", **data}, follow_redirects=False)
    assert r.status_code == 303
    return r.headers["location"]


def usage_rows(client):
    from app.db import get_session
    from app.models import LlmUsage

    db = next(get_session())
    return db.query(LlmUsage).all()


def test_start_shows_opening_turn(client, fake_llm):
    url = start(client)
    assert re.fullmatch(r"/chat/\d+", url)
    page = client.get(url).text
    assert "你好!你今天怎么样?" in page
    assert "Hello! How are you today?" in page
    assert len(fake_llm.calls) == 1


def test_turn_shows_hanzi_pinyin_english_corrections(client, fake_llm):
    url = start(client)
    fake_llm.outputs = [reply("你喜欢喝什么茶?", reply_pinyin="nǐ xǐhuan hē shénme chá?",
                              reply_english="What tea do you like?",
                              corrections=[{"said": "我喜欢茶喝", "better": "我喜欢喝茶",
                                            "why": "Verb before object."}],
                              new_words=[{"hanzi": "茶", "pinyin": "chá", "english": "tea"}])]
    r = client.post(f"{url}/turn", data={"text": "我喜欢茶喝"}, headers=HX)
    assert r.status_code == 200
    html = r.text
    assert "我喜欢茶喝" in html                       # user turn
    assert "wǒ xǐ huān chá hē" in html               # user pinyin from pypinyin
    assert "你喜欢喝什么茶?" in html and "nǐ xǐhuan hē shénme chá?" in html
    assert "What tea do you like?" in html
    assert "我喜欢喝茶" in html and "Verb before object." in html
    # Stored, and shown again on reload.
    assert "Verb before object." in client.get(url).text


def test_history_and_due_words_sent(client, fake_llm):
    url = start(client)
    client.post(f"{url}/turn", data={"text": "我很好"}, headers=HX)
    client.post(f"{url}/turn", data={"text": "谢谢"}, headers=HX)
    msgs = fake_llm.calls[-1]["messages"]
    assert msgs[0]["role"] == "system"
    roles = [m["role"] for m in msgs[1:]]
    assert roles == ["user", "assistant", "user", "assistant", "user"]
    assert msgs[-1]["content"].endswith("David: 谢谢")


def test_usage_logged_per_call(client, fake_llm):
    url = start(client)
    fake_llm.outputs = ["garbage", reply()]
    client.post(f"{url}/turn", data={"text": "你好"}, headers=HX)
    rows = usage_rows(client)
    assert len(rows) == 3  # opening + failed attempt + retry
    assert all(r.input_tokens == 100 and r.cached_tokens == 60 for r in rows)
    assert sum(r.turn_id is not None for r in rows) == 3


def test_failure_shows_error_and_stores_nothing(client, fake_llm):
    url = start(client)
    fake_llm.outputs = ["garbage"]
    r = client.post(f"{url}/turn", data={"text": "你好吗"}, headers=HX)
    assert 'class="bubble error"' in r.text
    assert "was not saved" in r.text
    assert client.get(url).text.count('class="bubble user"') == 0
    rows = usage_rows(client)
    assert sum(r.turn_id is None for r in rows) == 2


def test_opening_failure_still_opens_session(client, fake_llm):
    fake_llm.outputs = ["garbage"]
    url = start(client)
    assert url.endswith("?start_failed=1")
    assert "could not start" in client.get(url).text


def test_scenario_mode(client, fake_llm):
    url = start(client, mode="scenario", scenario="order_food")
    assert "Order food" in client.get(url).text
    assert "waiter" in fake_llm.calls[0]["messages"][0]["content"]
    # Unknown scenario falls back to free talk.
    url2 = start(client, mode="scenario", scenario="nope")
    assert "Free talk" in client.get(url2).text


def test_end_session(client):
    url = start(client)
    client.post(f"{url}/end")
    page = client.get(url).text
    assert "has ended" in page and 'id="composer"' not in page


def test_chat_index_lists_sessions(client):
    start(client)
    page = client.get("/chat").text
    assert "Recent" in page and "Free talk" in page
