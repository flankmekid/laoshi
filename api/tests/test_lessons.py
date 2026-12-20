"""Lesson content is hand written, so check what the player and progress rely on."""

import json
from collections import Counter

import pytest

from app.services.content import lesson_part, lessons, step_index, step_results
from tests.test_learning import event, sync



@pytest.mark.parametrize("lesson", lessons().values(), ids=lambda lesson: lesson["id"])
def test_lesson_is_playable(lesson):
    steps = lesson["steps"]
    ids = [step["id"] for step in steps]
    assert len(ids) == len(set(ids))
    assert set(lesson.get("legacy_steps", [])) <= set(ids)
    introduced = [word for step in steps if step["kind"] == "words" for word in step["words"]]
    assert sorted(introduced) == sorted(lesson["words"])
    for step in steps:
        if step["kind"] == "words":
            assert len(step["words"]) <= 3
        elif step["kind"] in ("choose", "listen"):
            assert step["word"] in lesson["words"]
            assert step["options"].count(step["answer"]) == 1
        elif step["kind"] == "order":
            assert Counter(step["tiles"]) == Counter(step["answer"])
            assert step["tiles"] != step["answer"]
        elif step["kind"] == "reading":
            for question in step["questions"]:
                assert question["options"].count(question["answer"]) == 1
                assert len(set(question["options"])) == 3
        elif step["kind"] == "roleplay":
            assert len(step["exchanges"]) >= 3
            for exchange in step["exchanges"]:
                assert any(reply["good"] for reply in exchange["replies"])
                assert all(reply["good"] or reply["why"] for reply in exchange["replies"])


def test_the_path_is_complete_and_varied():
    bands = Counter(lesson["band"] for lesson in lessons().values())
    assert bands == {band: 10 for band in range(1, 8)}
    shapes = Counter(tuple(step["kind"] for step in lesson["steps"]) for lesson in lessons().values())
    assert max(shapes.values()) <= 12


def test_old_positions_keep_their_meaning():
    lesson = lessons()["ordering-food"]
    for position, name in enumerate(lesson["legacy_steps"]):
        assert lesson["steps"][step_index(lesson, position, None)]["id"] == name
    # The old order is kept, so nobody resumes behind a step they had finished.
    places = [step_index(lesson, n, None) for n in range(len(lesson["legacy_steps"]))]
    assert places == sorted(places)
    assert step_results(lesson, {"2": True, "reading": False}) == {"choose-cup": True, "reading": False}
    assert lesson_part(lesson, 0) == {"number": 1, "of": 6, "title": "At the counter"}


async def test_progress_from_old_and_new_clients_only_moves_forward(client, conn, user_id):
    async def card():
        items = (await client.get("/api/lessons")).json()["lessons"]
        return next(item for item in items if item["id"] == "ordering-food")["progress"]

    await conn.execute(
        "insert into lesson_progress (user_id, lesson_id, step, results) "
        "values (%s, 'ordering-food', 6, %s)",
        (user_id, json.dumps({"2": True})),
    )
    assert (await card())["step_id"] == "choose-price"
    base = {"lesson_id": "ordering-food", "status": "started"}
    await sync(client, event(lesson={**base, "step": 3, "step_id": "words-drink"}))
    assert (await card())["step_id"] == "choose-price"
    await sync(client, event(lesson={**base, "step": 9, "results": {"9": True}}))
    progress = await card()
    assert progress["step_id"] == "roleplay"
    assert progress["part"]["title"] == "Dinner for two"
    assert (await client.get("/api/progress")).json()["scenes"] == 1
