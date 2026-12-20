"""Reviews, skill evidence, the queue, suggestions and rewards, through the real API."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta
from uuid import uuid4

from app.services.review_queue import fit_budget, interleave
from app.services.rewards import streak
from app.services.suggestions import note_words
from app.timeutil import study_day, utcnow
from tests.conftest import client_for


def event(**payload) -> dict:
    return {"event_id": str(uuid4()), "occurred_at": utcnow().isoformat(), **payload}


async def sync(client, *events) -> list[dict]:
    response = await client.post("/api/sync", json={"events": list(events)})
    assert response.status_code == 200, response.text
    return response.json()["results"]


async def deck(client, *hanzi) -> None:
    body = {"items": [{"hanzi": h} for h in hanzi], "added_from": "review"}
    assert (await client.post("/api/words/deck", json=body)).status_code == 200


async def queue(client, **params) -> dict:
    return (await client.get("/api/review/queue", params=params)).json()


async def test_a_review_retry_counts_once(client, conn, user_id):
    card = (await queue(client))["new"][0]
    review = event(review={"user_word_id": card["user_word_id"], "rating": 3, "version": 0})
    first, again = (await sync(client, review))[0], (await sync(client, review))[0]
    assert first["status"] == "applied"
    assert first["card"]["version"] == 1
    assert again["status"] == "duplicate"
    cur = await conn.execute("select count(*) as n from review_logs where user_id = %s", (user_id,))
    assert (await cur.fetchone())["n"] == 1


async def test_two_devices_cannot_grade_the_same_showing(client, conn, user_id):
    card = (await queue(client))["new"][0]
    reviews = [
        event(review={"user_word_id": card["user_word_id"], "rating": rating, "version": 0})
        for rating in (3, 1)
    ]
    results = await asyncio.gather(*(sync(client, review) for review in reviews))
    assert sorted(r[0]["status"] for r in results) == ["applied", "conflict"]
    cur = await conn.execute("select count(*) as n from review_logs where user_id = %s", (user_id,))
    assert (await cur.fetchone())["n"] == 1


async def test_a_bad_event_does_not_block_the_outbox(client):
    card = (await queue(client))["new"][0]
    results = await sync(
        client,
        event(review={"user_word_id": 999_999_999, "rating": 3}),
        event(attempt={"skill": "listening", "source": "practice", "result": "success"}),
        {"event_id": "nonsense"},
        event(review={"user_word_id": card["user_word_id"], "rating": 3}),
    )
    assert [r["status"] for r in results] == ["rejected", "rejected", "rejected", "applied"]


async def test_another_account_cannot_grade_my_card(app, client, conn):
    from tests.conftest import add_user

    card = (await queue(client))["new"][0]
    async with client_for(app, await add_user(conn)) as stranger:
        results = await sync(
            stranger, event(review={"user_word_id": card["user_word_id"], "rating": 1})
        )
    assert results[0]["status"] == "rejected"


async def test_only_explicit_unaided_grades_create_a_schedule(client, conn, user_id):
    await queue(client)
    attempt = {"skill": "handwriting", "source": "ink", "character": "月"}
    await sync(
        client,
        event(attempt={**attempt, "result": "success", "assistance": "trace"}),
        event(attempt={**attempt, "result": "success"}),
        event(attempt={"skill": "meaning", "source": "lookup", "result": "exposure", "hanzi": "月亮"}),
    )
    cur = await conn.execute("select * from skill_cards where user_id = %s", (user_id,))
    assert await cur.fetchall() == []

    await sync(client, event(attempt={**attempt, "result": "success", "rating": 3}))
    cur = await conn.execute("select * from skill_cards where user_id = %s", (user_id,))
    cards = await cur.fetchall()
    assert [(c["skill"], c["item_key"], c["reps"]) for c in cards] == [("handwriting", "月", 1)]

    refused = await sync(
        client, event(attempt={**attempt, "result": "success", "rating": 3, "assistance": "trace"})
    )
    assert refused[0]["status"] == "rejected"


async def test_a_due_skill_joins_the_single_queue(client, conn, user_id):
    await queue(client)
    await sync(
        client,
        event(attempt={"skill": "listening", "source": "practice", "result": "success",
                       "rating": 3, "hanzi": "月亮"}),
    )
    await conn.execute(
        "update skill_cards set due = now() - interval '1 day' where user_id = %s", (user_id,)
    )
    await conn.execute(
        "update skill_events set occurred_at = now() - interval '1 day' where user_id = %s",
        (user_id,),
    )
    data = await queue(client)
    check = next(item for item in data["items"] if item.get("skill"))
    assert check["skill"] == "listening"
    assert check["exercise"]["answer"] == "月亮"
    assert "月亮" in check["exercise"]["options"]
    assert data["counts"]["skills_due"] == 1


def test_skill_checks_keep_away_from_the_same_word():
    cards = [{"word": {"id": n, "hanzi": f"字{n}"}} for n in range(12)]
    cards[4]["word"]["hanzi"] = "月亮"
    checks = [{"skill": "handwriting", "character": "月", "word": None}]
    mixed = interleave(cards, checks)
    assert len(mixed) == 13
    distance = abs(mixed.index(checks[0]) - mixed.index(cards[4]))
    assert distance > 5
    # With nowhere safe to go, the check waits for another session.
    assert interleave(cards[3:6], checks) == cards[3:6]


def test_a_busy_day_reports_what_it_postponed():
    due, skills, new = [{}] * 40, [{}] * 5, [{}] * 10
    kept_due, kept_skills, kept_new, postponed = fit_budget(due, skills, new, 5, 10.0)
    assert (len(kept_due), len(kept_skills), len(kept_new)) == (30, 0, 0)
    assert postponed == 15
    assert fit_budget(due, skills, new, None, 10.0) == (due, skills, new, 0)


async def test_chat_words_have_their_own_limit(client, conn, user_id):
    before = await queue(client)
    cur = await conn.execute(
        "select id from words where hsk_band = 4 order by id limit 5"
    )
    word_ids = [row["id"] for row in await cur.fetchall()]
    await note_words(conn, user_id, word_ids, lookup=True, context="月亮代表我的心")

    items = (await client.get("/api/suggestions")).json()["items"]
    assert len(items) == 3
    assert (await client.get("/api/suggestions")).json()["items"] == items

    first, second = items[0]["id"], items[1]["id"]
    for path, action in ((first, "approve"), (second, "approve"), (second, "undo")):
        response = await client.post(f"/api/suggestions/{path}", json={"action": action})
        assert response.status_code == 200
    after = await queue(client)
    assert len(after["new"]) == len(before["new"]) + 1
    assert after["new"][0]["word"]["id"] == items[0]["word"]["id"]


async def test_saving_to_the_notebook_never_schedules_a_review(client, conn, user_id):
    await queue(client)
    cur = await conn.execute("select count(*) as n from user_words where user_id = %s", (user_id,))
    before = (await cur.fetchone())["n"]
    entry = {"kind": "word", "title": "月亮", "data": {"from": "Moon Tang"}}
    saved = event(notebook=entry)
    assert [r["status"] for r in await sync(client, saved)] == ["applied"]
    assert [r["status"] for r in await sync(client, saved)] == ["duplicate"]
    cur = await conn.execute("select count(*) as n from user_words where user_id = %s", (user_id,))
    assert (await cur.fetchone())["n"] == before
    entries = (await client.get("/api/notebook")).json()["entries"]
    assert [e["title"] for e in entries] == ["月亮"]


async def test_a_long_break_offers_a_diagnostic(client, conn, user_id):
    cards = (await queue(client))["new"][:4]
    await sync(
        client,
        *(event(review={"user_word_id": c["user_word_id"], "rating": 3}) for c in cards),
    )
    assert (await queue(client))["offer_diagnostic"] is False
    await conn.execute(
        "update review_logs set reviewed_at = reviewed_at - interval '30 days' where user_id = %s",
        (user_id,),
    )
    data = await queue(client)
    assert data["offer_diagnostic"] is True
    sample = (await client.get("/api/review/diagnostic")).json()["items"]
    assert len(sample) == 4


async def test_quests_pay_once_and_moonlight_needs_coins(client, conn, user_id):
    cards = (await queue(client))["new"][:10]
    await sync(
        client,
        *(event(review={"user_word_id": c["user_word_id"], "rating": 3}) for c in cards),
    )
    first = (await client.get("/api/progress")).json()
    again = (await client.get("/api/progress")).json()
    assert first["coins"] == again["coins"] > 0
    assert next(q for q in first["daily"] if q["id"] == "cards")["done"] is True
    assert first["streak"]["current"] == 1
    assert first["studied_today"] is True
    assert sum(item["coins"] for item in first["receipt"]) == first["coins"]
    assert again["receipt"] == []

    assert (await client.post("/api/shop/moonlight")).status_code == 409
    wear = {"settings": {"outfit": "moonlight"}}
    assert (await client.patch("/api/me", json=wear)).status_code == 409
    await conn.execute(
        "insert into reward_ledger (user_id, ref_key, reason, coins) values (%s, 'gift', 'x', 600)",
        (user_id,),
    )
    bought = await asyncio.gather(*(client.post("/api/shop/moonlight") for _ in range(3)))
    assert [r.status_code for r in bought] == [200] * 3
    assert (await client.get("/api/shop")).json()["coins"] == first["coins"]
    assert (await client.patch("/api/me", json=wear)).status_code == 200


def test_a_missed_day_ends_the_run_but_keeps_the_best():
    today = date(2026, 12, 19)
    days = {today - timedelta(days=n) for n in (1, 2, 3)}
    assert streak(days, today) == (3, 3)
    assert streak(days, today + timedelta(days=5)) == (0, 3)


def test_the_study_day_follows_the_local_midnight():
    late = utcnow().replace(year=2026, month=12, day=19, hour=22, minute=30)
    assert study_day(late, "Europe/Bucharest") == date(2026, 12, 20)
    assert study_day(late, "UTC") == date(2026, 12, 19)


async def test_guided_practice_works_without_a_model(app, client):
    cards = (await queue(client))["new"][:4]
    await sync(
        client,
        *(event(review={"user_word_id": c["user_word_id"], "rating": 1}) for c in cards),
    )
    model, app.state.llm = app.state.llm, None
    try:
        session = (await client.post("/api/sessions")).json()["session"]
        practice = (await client.post(f"/api/sessions/{session['id']}/practice")).json()
    finally:
        app.state.llm = model
    assert len(practice["exercises"]) == 4
    assert practice["prompts"] == []
    assert "without AI" in practice["notice"]
    summary = (await client.get("/api/review/summary")).json()
    assert summary["reviews"] == 4
    assert len(summary["hardest"]) == 4
