"""Study progress, keepsakes, the warm-up and letters, through the real API."""

from __future__ import annotations

import asyncio
import json
from datetime import timedelta
from uuid import uuid4

from app.services.content import letters
from app.services.study import fraction
from app.services.tests_gen import expected_text
from app.timeutil import utcnow
from tests.conftest import add_user, client_for
from tests.test_learning import deck, event, queue, sync


async def words_in(conn, band: int, limit: int) -> list[dict]:
    cur = await conn.execute(
        "select id, hanzi from words where hsk_band = %s order by id limit %s", (band, limit)
    )
    return await cur.fetchall()


async def practise(conn, user_id, words, *, days_ago=0, result="success", **more) -> None:
    fields = {"skill": "meaning", "source": "practice", "assistance": "none", "character": None, **more}
    for word in words:
        await conn.execute(
            "insert into skill_events (user_id, event_id, skill, source, assistance, character, "
            "word_id, result, occurred_at) values (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (user_id, uuid4(), fields["skill"], fields["source"], fields["assistance"],
             fields["character"], word["id"], result, utcnow() - timedelta(days=days_ago)),
        )


async def know(conn, user_id, words, stability=30.0, rating=3) -> None:
    for word in words:
        await conn.execute(
            "insert into user_words (user_id, word_id, reps, state, stability, last_rating, "
            "last_review, due) values (%s, %s, 3, 2, %s, %s, now(), now() + interval '20 days') "
            "on conflict (user_id, word_id) do update set stability = excluded.stability, "
            "last_rating = excluded.last_rating",
            (user_id, word["id"], stability, rating),
        )


async def band(client, number=1) -> dict:
    data = (await client.get("/api/study")).json()
    return next(item for item in data["bands"] if item["band"] == number)


async def held(client) -> dict[str, dict]:
    items = (await client.get("/api/keepsakes")).json()["items"]
    return {item["id"]: item for item in items}


async def test_ten_words_move_through_every_stage(client, conn, user_id):
    await client.get("/api/me")
    ten = await words_in(conn, 1, 10)
    empty = await band(client)
    assert (empty["total"], empty["fraction"]) == (300, 0)

    await practise(conn, user_id, ten, days_ago=1, result="fail")
    assert round((await band(client))["fraction"], 4) == 0.0033
    await practise(conn, user_id, ten, days_ago=1)
    await practise(conn, user_id, ten, days_ago=1)
    state = await band(client)
    assert (state["recalled"], round(state["fraction"], 4)) == (10, 0.0117)
    assert state["today"] == {"recalled": 0, "practised": 0, "again": 0}

    await practise(conn, user_id, ten)
    state = await band(client)
    assert (state["later"], round(state["fraction"], 4)) == (10, 0.0217)
    assert state["today"] == {"recalled": 10, "practised": 0, "again": 10}

    await know(conn, user_id, ten)
    state = await band(client)
    assert (state["known"], state["later"], round(state["fraction"], 4)) == (10, 0, 0.0333)
    await know(conn, user_id, ten, rating=1)
    state = await band(client)
    assert (state["known"], state["later"]) == (0, 10)


async def test_only_graded_attempts_on_the_exact_word_count(client, conn, user_id):
    await client.get("/api/me")
    cur = await conn.execute(
        "select id, hanzi from words where hsk_band = 1 and length(hanzi) = 2 order by id limit 5"
    )
    looked, traced, written, hinted, chatted = await cur.fetchall()
    await practise(conn, user_id, [looked], result="exposure", source="lookup")
    await practise(conn, user_id, [traced], skill="handwriting", assistance="trace", character="月")
    await practise(conn, user_id, [written], skill="handwriting", character=written["hanzi"][0])
    assert (await band(client))["fraction"] == 0
    await practise(conn, user_id, [hinted], assistance="hint")
    await practise(conn, user_id, [chatted], skill="production", source="chat")
    state = await band(client)
    assert (state["tried"], state["recalled"]) == (1, 1)
    assert state["today"] == {"recalled": 1, "practised": 1, "again": 0}
    listed = (await client.get("/api/words", params={"today": True, "band": 1})).json()
    assert {item["id"] for item in listed["items"]} == {hinted["id"], chatted["id"]}


async def test_placed_words_earn_the_first_step_and_unopened_cards_nothing(client, conn, user_id):
    await queue(client)
    assert (await band(client))["fraction"] == 0
    for word in await words_in(conn, 2, 3):
        await conn.execute(
            "insert into user_words (user_id, word_id, reps, state, stability, last_rating, added_from) "
            "values (%s, %s, 1, 2, 7, 3, 'placement')",
            (user_id, word["id"]),
        )
    assert (await band(client, 2))["tried"] == 3


def test_fraction_handles_an_empty_and_a_full_band():
    none = {"tried": 0, "recalled": 0, "later": 0, "known": 0}
    assert fraction(none, 0) == 0
    assert fraction({**none, "known": 300}, 300) == 1
    assert fraction({**none, "later": 300}, 300) == 0.65
    assert 0 < fraction({**none, "tried": 1}, 5584) < 0.0001


async def test_one_review_counts_once_and_keeps_its_original_day(client, conn, user_id):
    card = (await queue(client))["new"][0]
    past = event(review={"user_word_id": card["user_word_id"], "rating": 3})
    past["occurred_at"] = (utcnow() - timedelta(days=2)).isoformat()
    await sync(client, past, past)
    state = await band(client)
    assert state["recalled"] == 1
    assert state["today"]["recalled"] == 0


async def test_study_never_changes_the_level(client, conn, user_id):
    await client.get("/api/me")
    before = (await client.get("/api/me")).json()["estimate"]
    await practise(conn, user_id, await words_in(conn, 1, 300), days_ago=1)
    await practise(conn, user_id, await words_in(conn, 1, 300))
    assert round((await band(client))["fraction"], 2) == 0.65
    assert (await client.get("/api/me")).json()["estimate"] == before


async def test_milestones_pay_once_and_survive_a_lapse(app, client, conn, user_id):
    await client.get("/api/me")
    ten = await words_in(conn, 1, 10)
    await know(conn, user_id, ten[:9])
    assert await held(client) == {}
    await know(conn, user_id, ten)
    # Saving any answer notes the milestone, even if a word lapses before the app asks.
    await sync(client, event(attempt={
        "skill": "meaning", "source": "lookup", "result": "exposure", "word_id": ten[0]["id"],
    }))
    await know(conn, user_id, ten, rating=1)
    milestone = (await held(client))["known-10"]
    assert (milestone["seen"], milestone["coins"], len(milestone["words"])) == (False, 20, 3)
    assert (await client.get("/api/me")).json()["keepsakes"] == ["known-10"]

    opened = await asyncio.gather(*(client.post("/api/keepsakes/known-10/open") for _ in range(4)))
    assert sorted(r.json()["earned"] for r in opened) == [0, 0, 0, 20]
    assert (await client.get("/api/progress")).json()["coins"] == 20
    assert (await held(client))["known-10"]["seen"] is True
    async with client_for(app, await add_user(conn)) as stranger:
        assert await held(stranger) == {}
        assert (await stranger.post("/api/keepsakes/known-10/open")).json()["earned"] == 0


async def test_a_lower_threshold_earns_no_milestone(client, conn, user_id):
    await client.get("/api/me")
    await know(conn, user_id, await words_in(conn, 1, 10), stability=5)
    await client.patch("/api/me", json={"settings": {"known_stability_days": 1}})
    assert (await band(client))["known"] == 10
    assert await held(client) == {}


async def test_open_all_pays_every_waiting_milestone(client, conn, user_id):
    await client.get("/api/me")
    await know(conn, user_id, await words_in(conn, 1, 240))
    items = await held(client)
    assert set(items) == {"known-10", "known-50", "known-100", "level-1"}
    assert (await client.post("/api/keepsakes/all/open")).json()["earned"] == 120


async def test_the_early_keepsake_needs_ten_words_on_two_days(client, conn, user_id):
    await client.get("/api/me")
    ten = await words_in(conn, 1, 10)
    await practise(conn, user_id, ten, days_ago=1)
    await practise(conn, user_id, ten[:9])
    assert await held(client) == {}
    await practise(conn, user_id, ten[9:])
    assert (await held(client))["recalled-10"]["coins"] == 0


async def test_passing_a_band_test_brings_a_letter_but_no_known_words(client, conn, user_id):
    assert (await client.get("/api/letters/1")).status_code == 404
    test = (await client.post("/api/tests", json={"band": 1, "kind": "band"})).json()
    cur = await conn.execute("select items from tests where id = %s", (test["id"],))
    answers = [
        expected_text(item) if item["type"] == "word_order" else item["answer_index"]
        for item in (await cur.fetchone())["items"]
    ]
    result = (await client.post(f"/api/tests/{test['id']}/submit", json={"answers": answers})).json()
    assert result["passed"]
    letter = (await client.get("/api/letters/1")).json()
    assert letter["lines"][0]["tokens"]
    assert (await band(client))["known"] == 0
    assert set(await held(client)) == {"letter-1"}


async def test_letters_stay_inside_their_band(conn, user_id):
    from app.services.store import segment_with_status

    assert set(letters()) == {str(n) for n in range(1, 8)}

    async def band_of(hanzi: str) -> int:
        cur = await conn.execute(
            "select min(hsk_band) as band from words where hanzi = %s", (hanzi,)
        )
        return (await cur.fetchone())["band"] or 99

    async def readable(word: str, number: int) -> bool:
        """A word of the band, or a compound such as 很多 that splits into words of the band."""
        return await band_of(word) <= number or any([
            await readable(word[:at], number) and await readable(word[at:], number)
            for at in range(1, len(word))
        ])

    hard = {}
    for number, letter in letters().items():
        for line in [{"zh": letter["title"]}, *letter["lines"]]:
            for token in await segment_with_status(conn, user_id, line["zh"]):
                if token["kind"] == "word" and not await readable(token["text"], int(number)):
                    hard.setdefault(number, []).append((token["text"], token["hsk_band"]))
    assert hard == {}


async def test_the_warm_up_uses_yesterday_and_leaves_the_schedule_alone(client, conn, user_id):
    await client.get("/api/me")
    assert (await client.get("/api/warmup")).json() == {"exercises": []}
    words = await words_in(conn, 1, 8)
    await practise(conn, user_id, words[:6], days_ago=1)
    await practise(conn, user_id, words[6:7], days_ago=3)
    await deck(client, words[0]["hanzi"])
    await conn.execute(
        "update user_words set reps = 1, due = now() where user_id = %s", (user_id,)
    )
    exercises = (await client.get("/api/warmup")).json()["exercises"]
    ids = {exercise["word_id"] for exercise in exercises}
    assert ids == {word["id"] for word in words[1:6]}
    assert all(len(exercise["options"]) == 4 for exercise in exercises)

    first = exercises[0]
    await sync(client, event(attempt={
        "skill": first["skill"], "source": "practice", "result": "success", "word_id": first["word_id"],
    }))
    cur = await conn.execute("select count(*) as n from skill_cards where user_id = %s", (user_id,))
    assert (await cur.fetchone())["n"] == 0
    assert first["word_id"] not in {
        exercise["word_id"] for exercise in (await client.get("/api/warmup")).json()["exercises"]
    }


async def test_week_and_month_describe_real_days(client, conn, user_id):
    await client.get("/api/me")
    await practise(conn, user_id, await words_in(conn, 1, 2))
    week = (await client.get("/api/progress")).json()["week"]
    assert len(week) == 7
    assert [day["studied"] for day in week] == [day["today"] for day in week]
    today = next(day["date"] for day in week if day["today"])
    year, month, _ = map(int, today.split("-"))
    report = (await client.get(f"/api/progress/{year}/{month}")).json()
    assert (report["words_practised"], report["words_recalled"]) == (2, 2)
    assert report["example"]["hanzi"] in report["example"]["example_zh"]
    empty = (await client.get("/api/progress/2021/1")).json()
    assert (empty["words_practised"], empty["example"]) == (0, None)
    assert json.dumps(report)
