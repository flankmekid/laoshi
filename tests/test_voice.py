"""Voice turn pipeline with stub engines (no model weights, no ffmpeg)."""

import shutil
import wave

import pytest

from app.speech import audio as audio_util
from app.speech.sensevoice import clean_transcript
from tests.fakes import reply


@pytest.fixture(autouse=True)
def fake_ffmpeg(monkeypatch):
    async def convert(src, dst, timeout=20.0):
        shutil.copyfile(src, dst)
    monkeypatch.setattr(audio_util, "to_wav_16k_mono", convert)


def start(client):
    return client.post("/chat", data={"mode": "free"}, follow_redirects=False).headers["location"]


def send_clip(client, session_id, data=b"\x1aE\xdf\xa3" + b"\0" * 1000, mime="audio/webm"):
    return client.post("/api/turn", data={"session_id": str(session_id)},
                       files={"audio": ("clip.webm", data, mime)})


def test_voice_turn(client, fake_llm, fake_voice, tmp_path):
    url = start(client)
    sid = int(url.rsplit("/", 1)[1])
    fake_llm.outputs = [reply("你喜欢什么茶?", reply_english="What tea do you like?")]
    r = send_clip(client, sid)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["transcript"] == "我喜欢喝茶"
    assert data["transcript_pinyin"] == "wǒ xǐ huān hē chá"
    assert data["reply"]["hanzi"] == "你喜欢什么茶?"
    assert data["reply"]["english"] == "What tea do you like?"
    assert data["audio_url"].startswith("/api/tts/")
    assert "bubble user" in data["html"] and "bubble tutor" in data["html"]
    assert {"convert", "stt", "llm", "total_to_text"} <= set(data["timings_ms"])
    # The tutor prompt got the transcript.
    assert fake_llm.calls[-1]["messages"][-1]["content"].endswith("David: 我喜欢喝茶")

    audio = client.get(data["audio_url"])
    assert audio.status_code == 200 and audio.headers["content-type"] == "audio/wav"
    assert audio.content[:4] == b"RIFF"
    assert fake_voice.tts.calls[-1] == ("你喜欢什么茶?", "zf_xiaoxiao")
    # Cached: a second request does not synthesize again.
    n = len(fake_voice.tts.calls)
    client.get(data["audio_url"])
    assert len(fake_voice.tts.calls) == n
    # The user's clip is kept on disk (deleted after 7 days by the cleanup job).
    assert list((tmp_path / "audio" / "rec").glob("*.webm"))


def test_empty_transcript(client, fake_voice):
    sid = int(start(client).rsplit("/", 1)[1])
    fake_voice.stt.text = ""
    r = send_clip(client, sid)
    assert r.status_code == 422 and "didn't catch" in r.json()["error"]


def test_tiny_upload_rejected(client):
    sid = int(start(client).rsplit("/", 1)[1])
    assert send_clip(client, sid, data=b"x").status_code == 422


def test_tutor_error_returns_transcript(client, fake_llm):
    sid = int(start(client).rsplit("/", 1)[1])
    fake_llm.outputs = ["garbage"]
    r = send_clip(client, sid)
    assert r.status_code == 502
    assert r.json()["transcript"] == "我喜欢喝茶"


def test_voice_off(client, fake_voice):
    sid = int(start(client).rsplit("/", 1)[1])
    fake_voice.state = "off"
    fake_voice._ready.set()
    r = send_clip(client, sid)
    assert r.status_code == 503 and "turned off" in r.json()["error"]


def test_tts_404_for_user_turn_and_word_audio(client):
    import json
    sid = int(start(client).rsplit("/", 1)[1])
    data = send_clip(client, sid).json()
    tutor_id = int(data["audio_url"].rsplit("/", 1)[1])
    assert client.get(f"/api/tts/{tutor_id - 1}").status_code == 404  # user turn
    client.post("/import", files={"file": ("w.csv", "hanzi,english\n茶,tea\n".encode(), "text/csv")})
    r = client.get("/api/tts/word/1")
    assert r.status_code == 200 and r.content[:4] == b"RIFF"


def test_tts_voice_setting(client, fake_voice):
    client.post("/settings", data={"hsk_level": "1", "daily_new_cards": "10", "tts_voice": "zm_yunxi"})
    sid = int(start(client).rsplit("/", 1)[1])
    data = send_clip(client, sid).json()
    client.get(data["audio_url"])
    assert fake_voice.tts.calls[-1][1] == "zm_yunxi"
    bad = client.post("/settings", data={"hsk_level": "1", "daily_new_cards": "10", "tts_voice": "nope"})
    assert bad.status_code == 422


def test_health_reports_voice(client):
    assert client.get("/health").json()["voice"] in ("loading", "ready")


def test_clean_transcript():
    assert clean_transcript("你今天做了什么？😊") == "你今天做了什么？"
    assert clean_transcript("🎼 你好 ") == "你好"


def test_wav_bytes(tmp_path):
    p = tmp_path / "x.wav"
    p.write_bytes(audio_util.wav_bytes([0.0, 0.5, -1.5], 16000))
    with wave.open(str(p)) as w:
        assert (w.getnchannels(), w.getframerate(), w.getnframes()) == (1, 16000, 3)
