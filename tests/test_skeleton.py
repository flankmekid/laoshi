def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert (body["status"], body["db"]) == ("ok", "ok")


def test_home_renders(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "老师" in r.text


def test_wal_mode(client, tmp_path):
    import sqlite3

    con = sqlite3.connect(tmp_path / "laoshi.db")
    assert con.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    con.close()


def test_settings_defaults(client):
    r = client.get("/settings")
    assert r.status_code == 200
    assert 'name="hsk_level"' in r.text


def test_settings_save_and_persist(client):
    r = client.post("/settings", data={"hsk_level": "3", "daily_new_cards": "15",
                                       "tts_voice": "zf_xiaoxiao", "llm_model": ""},
                    headers={"HX-Request": "true"})
    assert r.status_code == 200
    assert "Saved." in r.text
    assert "<html" not in r.text  # HTMX gets only the partial
    page = client.get("/settings").text
    assert 'value="3"' in page
    assert 'value="15"' in page
    # show_english was unchecked (absent) -> saved as False
    assert 'name="show_english" value="true" checked' not in page


def test_settings_rejects_out_of_range(client):
    r = client.post("/settings", data={"hsk_level": "12", "daily_new_cards": "10"})
    assert r.status_code == 422
    assert "at most 9" in r.text
    # nothing was written
    assert 'value="1"' in client.get("/settings").text
