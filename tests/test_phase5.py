"""Word inbox, due words in the prompt, scenarios and shadowing."""

import shutil

import pytest

from app.speech import audio as audio_util
from app.tutor.shadow import compare, normalize_for_compare
from tests.fakes import reply

HX = {"HX-Request": "true"}


@pytest.fixture(autouse=True)
def fake_ffmpeg(monkeypatch):
    async def convert(src, dst, timeout=20.0):
        shutil.copyfile(src, dst)
    monkeypatch.setattr(audio_util, "to_wav_16k_mono", convert)


def db_session():
    from app.db import get_session
    return next(get_session())


def chat_with_new_words(client, fake_llm, words):
    url = client.post("/chat", data={"mode": "free"}, follow_redirects=False).headers["location"]
    fake_llm.outputs = [reply("你喝咖啡吗?", new_words=words)]
    client.post(f"{url}/turn", data={"text": "我喜欢喝茶"}, headers=HX)
    return url


def test_new_word_becomes_fsrs_card(client, fake_llm):
    """Phase 5 done-condition: a word from a conversation can become an FSRS card."""
    chat_with_new_words(client, fake_llm, [{"hanzi": "咖啡", "pinyin": "kāfēi", "english": "coffee"}])
    page = client.get("/inbox").text
    assert "咖啡" in page and 'class="badge"' in page
    from app.models import WordInbox
    item = db_session().query(WordInbox).one()
    r = client.post(f"/inbox/{item.id}/accept", data={"pinyin": "ka1 fei1", "english": "coffee (drink)"},
                    headers=HX)
    assert "Added as a flashcard" in r.text
    from app.models import Card, Word
    db = db_session()
    w = db.query(Word).one()
    assert (w.hanzi, w.pinyin, w.english, w.source) == ("咖啡", "kā fēi", "coffee (drink)", "chat")
    assert db.query(Card).filter_by(word_id=w.id).one().last_review_at is None
    # It is now a new card in the review queue.
    review = client.get("/review").text
    assert "咖啡" in review and "1 new" in review
    assert 'class="badge"' not in client.get("/").text


def test_inbox_skips_known_and_rejected_words(client, fake_llm):
    client.post("/import", files={"file": ("w.csv", "hanzi,english\n茶,tea\n".encode(), "text/csv")})
    url = chat_with_new_words(client, fake_llm, [{"hanzi": "茶", "pinyin": "chá", "english": "tea"},
                                                 {"hanzi": "咖啡", "pinyin": "kāfēi", "english": "coffee"},
                                                 {"hanzi": "咖啡", "pinyin": "kāfēi", "english": "coffee"}])
    from app.models import WordInbox
    items = db_session().query(WordInbox).all()
    assert [i.hanzi for i in items] == ["咖啡"]
    client.post(f"/inbox/{items[0].id}/reject", headers=HX)
    fake_llm.outputs = [reply("好的", new_words=[{"hanzi": "咖啡", "pinyin": "kāfēi", "english": "coffee"}])]
    client.post(f"{url}/turn", data={"text": "我也喜欢"}, headers=HX)
    assert db_session().query(WordInbox).count() == 1  # not suggested again
    assert "Nothing waiting" in client.get("/inbox").text


def test_accept_all(client, fake_llm):
    chat_with_new_words(client, fake_llm, [{"hanzi": "咖啡", "pinyin": "", "english": "coffee"},
                                           {"hanzi": "牛奶", "pinyin": "niúnǎi", "english": "milk"}])
    client.post("/inbox/accept-all")
    from app.models import Word
    words = {w.hanzi: w for w in db_session().query(Word)}
    assert set(words) == {"咖啡", "牛奶"}
    assert words["咖啡"].pinyin == "kā fēi"  # blank pinyin filled by pypinyin


def test_due_words_in_prompt(client, fake_llm):
    client.post("/import", files={"file": ("w.csv", "hanzi,pinyin,english\n茶,chá,tea\n".encode(), "text/csv")})
    page = client.get("/review").text
    import re
    cid = re.search(r'/review/(\d+)/rate', page).group(1)
    ver = re.search(r'name="version" value="([^"]*)"', page).group(1)
    client.post(f"/review/{cid}/rate", data={"rating": "1", "version": ver, "shown_at": "0"}, headers=HX)
    url = client.post("/chat", data={"mode": "free"}, follow_redirects=False).headers["location"]
    client.post(f"{url}/turn", data={"text": "你好"}, headers=HX)
    last = fake_llm.calls[-1]["messages"][-1]["content"]
    assert "Review words" in last and "茶 (chá, tea)" in last
    # Due words are only in the last message, not in the cached prefix.
    assert all("茶 (chá" not in m["content"] for m in fake_llm.calls[-1]["messages"][:-1])


def test_compare():
    r = compare("我每天早上喝一杯茶。", "我每天早上喝1杯咖啡")
    assert r["score"] == 89 and not r["perfect"]
    assert [m["ch"] for m in r["marks"] if not m["ok"]] == ["茶"]
    assert r["extra"] == ["咖啡"]
    assert compare("你好!", "你好")["perfect"]
    assert compare("你好", "")["score"] == 0
    assert normalize_for_compare("3个人,21岁,10点") == "三个人二十一岁十点"


def test_shadowing_flow(client, fake_llm, fake_voice):
    assert "New sentence" in client.get("/shadow").text
    fake_llm.outputs = ['{"hanzi": "我每天喝茶。", "pinyin": "wǒ měitiān hē chá.", "english": "I drink tea every day."}']
    r = client.post("/shadow/next", headers=HX)
    assert "我每天喝茶。" in r.text and "I drink tea every day." in r.text
    import re
    turn_id = re.search(r'data-turn="(\d+)"', r.text).group(1)
    assert client.get(f"/api/tts/{turn_id}").status_code == 200  # audio for the target
    fake_voice.stt.text = "我每天喝咖啡"
    res = client.post(f"/api/shadow/{turn_id}", files={"audio": ("c.webm", b"\0" * 500, "audio/webm")})
    assert res.status_code == 200
    data = res.json()
    assert data["score"] == 80 and not data["perfect"]  # 4 of 5 target characters
    assert "咖啡" in data["html"]
    # The shadowing session does not show up as a conversation.
    assert "Recent" not in client.get("/chat").text


def test_shadowing_fallback_when_llm_down(client, fake_llm):
    fake_llm.outputs = ["garbage"]
    r = client.post("/shadow/next", headers=HX)
    assert r.status_code == 200
    assert "tutor is unavailable" in r.text
    assert 'class="b-hanzi big"' in r.text


def test_shadow_attempt_rejects_chat_turns(client, fake_llm):
    url = client.post("/chat", data={"mode": "free"}, follow_redirects=False).headers["location"]
    from app.models import Turn
    tutor = db_session().query(Turn).filter_by(role="tutor").first()
    r = client.post(f"/api/shadow/{tutor.id}", files={"audio": ("c.webm", b"\0" * 500, "audio/webm")})
    assert r.status_code == 404
