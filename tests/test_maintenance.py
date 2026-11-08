"""Audio cleanup, backups, and the cost page."""

import os
import sqlite3
import time
from datetime import datetime

from app import maintenance
from app.models import ChatSession, LlmUsage, Turn
from app.usage import by_month


def test_cleanup_audio(db, tmp_path):
    audio = tmp_path / "audio"
    (audio / "rec").mkdir(parents=True)
    (audio / "tts").mkdir()
    old_rec, new_rec = audio / "rec" / "old.webm", audio / "rec" / "new.webm"
    old_tts = audio / "tts" / "turn-2.wav"
    for f in (old_rec, new_rec, old_tts):
        f.write_bytes(b"x")
    eight_days_ago = time.time() - 8 * 86400
    for f in (old_rec, old_tts):
        os.utime(f, (eight_days_ago, eight_days_ago))

    s = ChatSession(mode="free")
    db.add(s)
    db.flush()
    db.add_all([Turn(session_id=s.id, role="user", hanzi="你好", audio_path="rec/old.webm"),
                Turn(session_id=s.id, role="tutor", hanzi="你好!", audio_path="tts/turn-2.wav"),
                Turn(session_id=s.id, role="user", hanzi="再见", audio_path="rec/new.webm")])
    db.commit()

    assert maintenance.cleanup_audio(db, audio) == 2
    assert not old_rec.exists() and not old_tts.exists() and new_rec.exists()
    paths = {t.hanzi: t.audio_path for t in db.query(Turn)}
    assert paths == {"你好": None, "你好!": None, "再见": "rec/new.webm"}  # text kept


def test_backup_and_prune(tmp_path):
    src = tmp_path / "live.db"
    con = sqlite3.connect(src)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE t (x)")
    con.execute("INSERT INTO t VALUES (42)")
    con.commit()  # leave the connection open: a live WAL database

    out = tmp_path / "backups"
    for day in range(1, 17):
        maintenance.backup_database(src, out, now=datetime(2026, 11, day, 3, 5))
    con.close()
    files = sorted(p.name for p in out.glob("laoshi-*.db"))
    assert len(files) == 14 and files[0] == "laoshi-20261103.db" and files[-1] == "laoshi-20261116.db"
    copy = sqlite3.connect(out / files[-1])
    assert copy.execute("SELECT x FROM t").fetchone() == (42,)
    copy.close()
    assert maintenance.latest_backup(out).name == "laoshi-20261116.db"


def test_backup_due():
    d = maintenance.backup_due
    from pathlib import Path
    empty = Path("/nonexistent-dir")
    assert not d(empty, datetime(2026, 11, 8, 2, 59))
    assert d(empty, datetime(2026, 11, 8, 3, 0))


def test_usage_by_month(db):
    db.add_all([
        LlmUsage(purpose="chat", model="m", input_tokens=1000, cached_tokens=800, output_tokens=100,
                 cost_usd=0.01, created_at=datetime(2026, 11, 2)),
        LlmUsage(purpose="shadow", model="m", input_tokens=1000, cached_tokens=0, output_tokens=50,
                 cost_usd=0.02, created_at=datetime(2026, 11, 5)),
        LlmUsage(purpose="chat", model="m", input_tokens=10, cached_tokens=0, output_tokens=1,
                 cost_usd=0.5, created_at=datetime(2026, 9, 30)),
    ])
    db.commit()
    months = by_month(db, now=datetime(2026, 11, 8))
    assert [m.month for m in months] == ["2026-11", "2026-09"]
    nov = months[0]
    assert (nov.calls, nov.input_tokens, nov.cache_hit_pct) == (2, 2000, 40)
    assert abs(nov.cost_usd - 0.03) < 1e-9
    assert by_month(db, now=datetime(2026, 12, 1))[0].calls == 0  # empty current month shown


def test_settings_page_shows_cost_and_backup(client):
    page = client.get("/settings").text
    assert "LLM cost" in page and "$0.00" in page and "none yet" in page
    r = client.post("/settings/backup", follow_redirects=True)
    assert "Backup written." in r.text and "laoshi-" in r.text
