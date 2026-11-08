"""PDF import: pages rendered to images, read by the (fake) vision model, imported as words."""

import io
import json
import re
import time

from PIL import Image

from app.vocab.pdf_import import parse_page, render_pages

HX = {"HX-Request": "true"}


def make_pdf(pages=2) -> bytes:
    imgs = [Image.new("RGB", (600, 800), (255, 255, 255)) for _ in range(pages)]
    buf = io.BytesIO()
    imgs[0].save(buf, format="PDF", save_all=True, append_images=imgs[1:])
    return buf.getvalue()


def page_json(*words):
    return json.dumps({"words": [dict(zip(("hanzi", "pinyin", "english", "hsk_level"), w, strict=True))
                                 for w in words]}, ensure_ascii=False)


def wait_done(client, job_html, timeout=10):
    job_id = re.search(r"/import/job/(\w+)", job_html).group(1)
    deadline = time.time() + timeout
    while time.time() < deadline:
        html = client.get(f"/import/job/{job_id}").text
        if "Reading" not in html:
            return html
        time.sleep(0.05)
    raise AssertionError("PDF job did not finish")


def test_render_pages():
    images, total = render_pages(make_pdf(3), max_pages=2)
    assert total == 3 and len(images) == 2
    assert all(img[:2] == b"\xff\xd8" for img in images)  # JPEG


def test_parse_page():
    rows = parse_page('{"words": [{"hanzi": "爱", "pinyin": "ài", "english": "love", "hsk_level": 1}]}')
    assert rows == [{"hanzi": "爱", "pinyin": "ài", "english": "love", "hsk_level": "1"}]
    assert parse_page('{"words": []}') == []


def test_pdf_import_end_to_end(client, fake_llm):
    fake_llm.outputs = [
        page_json(("爱", "ài", "to love", "1"), ("八", "bā", "eight", "1")),
        page_json(("八", "bā", "eight", "1"), ("爸爸", "", "dad", ""), ("abc", "", "junk", "")),
    ]
    r = client.post("/import", files={"file": ("hsk1.pdf", make_pdf(2), "application/pdf")},
                    data={"source": "HSK1 pdf", "default_level": "1"}, headers=HX)
    assert r.status_code == 200 and "Reading" in r.text
    done = wait_done(client, r.text)
    assert "2 pages read" in done and "5 entries found" in done
    assert "<strong>3</strong> words added" in done      # 爱, 八, 爸爸
    assert "1 already in your list" in done              # 八 twice
    assert "has no Chinese characters" in done           # abc
    page = client.get("/words").text
    assert "爸爸" in page and "bà bà" in page              # pinyin filled in (pypinyin skips neutral tone)
    # Each page went to the model as an image in a user message.
    content = fake_llm.calls[0]["messages"][1]["content"]
    assert content[1]["type"] == "image_url"
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    # Usage logged per page.
    page = client.get("/settings").text
    assert "pdf_import 2 calls" in page


def test_pdf_page_failure_is_reported(client, fake_llm):
    fake_llm.outputs = ["garbage", "garbage", page_json(("爱", "ài", "to love", "1"))]
    r = client.post("/import", files={"file": ("x.pdf", make_pdf(2), "application/pdf")}, headers=HX)
    done = wait_done(client, r.text)
    assert "1 page(s) could not be read" in done
    assert "<strong>1</strong> word added" in done


def test_not_a_pdf(client):
    r = client.post("/import", files={"file": ("x.pdf", b"%PDF-nope", "application/pdf")}, headers=HX)
    assert "PDF import failed" in wait_done(client, r.text)


def test_unknown_job(client):
    assert client.get("/import/job/nope").status_code == 404
