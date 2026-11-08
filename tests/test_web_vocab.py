"""Import, word list and review screens through HTTP."""

import re

CSV = "hanzi,pinyin,english,hsk_level\n你好,ni3 hao3,hello,1\n谢谢,xie4 xie5,thank you,1\n茶,cha2,tea,2\n"
HX = {"HX-Request": "true"}


def do_import(client, text=CSV):
    return client.post("/import", files={"file": ("hsk.csv", text.encode(), "text/csv")},
                       data={"source": "HSK test"}, headers=HX)


def test_import_then_list(client):
    r = do_import(client)
    assert r.status_code == 200
    assert "<strong>3</strong> words added" in r.text
    page = client.get("/words").text
    assert "3 words" in page and "你好" in page and "nǐ hǎo" in page


def test_import_without_htmx_returns_full_page(client):
    r = client.post("/import", files={"file": ("x.csv", CSV.encode(), "text/csv")})
    assert "<html" in r.text and "words added" in r.text


def test_import_garbage_is_422(client):
    r = do_import(client, "nothing useful\n")
    assert r.status_code == 422


def test_search(client):
    do_import(client)
    for q, expect in [("nihao", "你好"), ("ni hao", "你好"), ("tea", "茶"), ("谢", "谢谢")]:
        r = client.get("/words", params={"q": q}, headers=HX)
        assert "1 word<" in r.text, q
        assert expect in r.text
    r = client.get("/words", params={"level": "2"}, headers=HX)
    assert "茶" in r.text and "你好" not in r.text
    r = client.get("/words", params={"q": "100%"}, headers=HX)
    assert "0 words" in r.text


def test_word_list_pagination(client):
    rows = "".join(f"{chr(0x4e00 + i)},e{i}\n" for i in range(130))
    do_import(client, "hanzi,english\n" + rows)
    first = client.get("/words").text
    assert first.count('class="hanzi-cell"') == 100
    assert "offset=100" in first
    more = client.get("/words", params={"offset": 100}, headers=HX).text
    assert more.count('class="hanzi-cell"') == 30
    assert "Load more" not in more


def _form(html):
    card_id = re.search(r'hx-post="/review/(\d+)/rate"', html).group(1)
    version = re.search(r'name="version" value="([^"]*)"', html).group(1)
    shown_at = re.search(r'name="shown_at" value="(\d+)"', html).group(1)
    return card_id, {"version": version, "shown_at": shown_at}


def test_review_full_session(client):
    do_import(client)
    client.post("/settings", data={"hsk_level": "1", "daily_new_cards": "10",
                                   "show_english": "true"})
    page = client.get("/review").text
    assert "3 new" in page and "Show answer" in page
    seen = []
    for _ in range(3):
        card_id, form = _form(page)
        seen.append(card_id)
        page = client.post(f"/review/{card_id}/rate", data={**form, "rating": "4"}, headers=HX).text
    assert len(set(seen)) == 3
    assert "做完了" in page
    assert "0 due" in page and "0 new" in page


def test_double_submit_rates_once(client):
    do_import(client)
    card_id, form = _form(client.get("/review").text)
    client.post(f"/review/{card_id}/rate", data={**form, "rating": "1"}, headers=HX)
    client.post(f"/review/{card_id}/rate", data={**form, "rating": "4"}, headers=HX)
    from app.db import get_session
    from app.models import Review
    db = next(client.app.dependency_overrides.get(get_session, get_session)())
    assert [r.rating for r in db.query(Review)] == [1]


def test_home_shows_counts(client):
    assert "Import a CSV list" in client.get("/").text
    do_import(client)
    page = client.get("/").text
    assert "Start review" in page and "3</span> new" in page
