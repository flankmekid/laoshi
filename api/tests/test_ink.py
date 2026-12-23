"""The word lists in Ink and the from-memory quest, through the real API."""

from tests.conftest import add_user
from tests.test_learning import event, sync
from tests.test_study import practise, words_in


async def ink_words(client, **params) -> dict:
    return (await client.get("/api/ink/words", params=params)).json()


async def test_only_words_the_learner_met_are_listed_latest_first(client, conn, user_id):
    # Opening the queue adds new cards that nobody has seen yet.
    await client.get("/api/review/queue")
    assert await ink_words(client) == {"struggling": [], "words": [], "total": 0}

    old, looked, added, private = await words_in(conn, 2, 4)
    await practise(conn, user_id, [old], days_ago=3)
    await practise(conn, user_id, [looked], days_ago=1, result="exposure", source="lookup")
    await practise(conn, await add_user(conn), [private])
    await client.post(
        "/api/words/deck", json={"items": [{"word_id": added["id"]}], "added_from": "chat"}
    )
    listed = await ink_words(client)
    assert listed["words"] == [added["hanzi"], looked["hanzi"], old["hanzi"]]
    assert await ink_words(client, limit=1, offset=1) == {
        "struggling": [], "words": [looked["hanzi"]], "total": 3,
    }


async def test_struggling_words_come_worst_first_and_recover(client, conn, user_id):
    await client.get("/api/me")
    forgot, hard, once_hard, traced = await words_in(conn, 1, 4)
    await practise(conn, user_id, [forgot, forgot], days_ago=2, result="fail")
    await practise(conn, user_id, [hard, hard, once_hard], days_ago=2, result="partial")
    await practise(conn, user_id, [traced], result="fail", assistance="trace")
    assert (await ink_words(client))["struggling"] == [forgot["hanzi"], hard["hanzi"]]
    await practise(conn, user_id, [forgot] * 5)
    assert (await ink_words(client))["struggling"] == [hard["hanzi"]]


async def test_a_poor_shape_the_learner_rated_good_is_no_struggle(client):
    written = {"skill": "handwriting", "source": "ink", "result": "fail"}
    await sync(
        client,
        event(attempt={**written, "character": "好", "rating": 3}),
        event(attempt={**written, "character": "月", "rating": 1}),
    )
    assert (await ink_words(client))["struggling"] == ["月"]


async def test_the_learners_grade_counts_for_the_memory_quest(client):
    async def quest() -> int:
        daily = (await client.get("/api/progress")).json()["daily"]
        return next(item["progress"] for item in daily if item["id"] == "ink")

    written = {"skill": "handwriting", "source": "ink", "character": "好"}
    for result, more, expected in (
        ("fail", {"rating": 1}, 0),
        ("success", {"assistance": "trace"}, 0),
        ("uncertain", {}, 0),
        ("uncertain", {"rating": 2}, 1),
        ("fail", {"rating": 3}, 2),
    ):
        await sync(client, event(attempt={**written, "result": result, **more}))
        assert await quest() == expected
