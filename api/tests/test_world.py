from app.services.exchange import QUESTIONS
from app.services.rewards import award
from tests.conftest import add_user, client_for
from tests.fakes import closing, phrase
from tests.test_chat import new_chat, send, messages


async def test_exchange(client, conn, user_id, app):
    url = "/api/world"
    state = (await client.get(url)).json()

    async def act(op, key="", status=200, **args):
        nonlocal state
        res = await client.post(url, json=dict(op=op, revision=state["revision"], key=key, **args))
        assert res.status_code == status, res.text
        if status == 200:
            state = res.json()

    await act("start", "a01", 422)
    await act("buy", "plant", 422)
    await act("profile", profile={"pair": "mf", "preferred": "Lin"})
    assert (await client.post(url, json={"op":"reset","revision":0})).status_code == 409
    for key in ["p01","a01"]:
        await act("quiz", key)
        while "quiz" in state:
            quiz = state["quiz"]
            correct = next(r[1] for r in QUESTIONS[key] if r[0] == quiz["text"])
            await act("answer", key, number=quiz["options"].index(correct))
        await act("start", key)
        await act("advance", key, number=0)
        assert (await client.get(url)).json()["runs"] == state["runs"]
        while key in state["runs"]:
            await act("advance", key, number=0)
    assert state["volunteer"] == "Xu Ning"
    assert state["question"] == "lake"
    await act("profile", status=422, profile={"pair":"ff"})
    await act("buy","plant",422)
    await award(conn, user_id, "test:coins", "Test", coins=300)
    await act("buy","plant")
    await act("buy","plant")
    assert state["coins"] == 200
    await act("place", "lamp", slot="desk_right")
    assert state["layout"]["lamp"] == "desk_right"
    await act("place", "lamp", 422, slot="floor_left")
    await act("buy", "scroll", 422, slot="desk_right")
    await act("buy", "scroll", slot="wall_left")
    assert state["coins"] == 80 and state["layout"]["scroll"] == "wall_left"
    await act("store", "scroll")
    assert "scroll" in state["owned"] and "scroll" not in state["layout"]
    await act("store", "bed", 422)
    assert state["layout"]["decor"] == "desk_left" and state["styles"]["decor"] == "photo_frame"
    await act("buy", "vase", 422)
    await act("buy", "lantern", 422)
    await act("place", "bed_navy", 422)
    await act("water")
    await act("water")
    assert state["growth"] == 1
    await act("place", "plant", 422, slot="desk_left")
    await act("place", "plant", slot="floor_left")
    await act("inspect","plant")
    await act("start","p01")
    while "p01" in state["runs"]:
        await act("advance","p01", number=int(len(state["runs"]["p01"]["blocks"][0]["choices"])>1))
    assert state["question"] == "lake"
    assert state["layout"]["plant"] == "floor_left"
    async with client_for(app,await add_user(conn)) as other:
        assert "profile" not in (await other.get(url)).json()
        assert "layout" not in (await other.get(url)).json()


async def test_boundaries(client, model):
    chat = await new_chat(client)
    from uuid import uuid4
    res = await client.post(f"/api/sessions/{chat}/turns",
                            json={"turn_id": str(uuid4()), "text": "send nudes"})
    assert res.status_code == 422
    assert not model.chats()
    assert not await messages(client, chat)
    model.stream = lambda body: [phrase("send"),phrase("nudes"),closing()]
    await send(client, chat, "What does 他妈的 mean?")
    assert "rephrase" in (await messages(client, chat))[-1]["text"]


def test_lesson_unlock_retires_in_progress_challenge():
    from app.services.exchange import GATES, chapter, gates
    lesson, targets, _ = GATES["p01"]
    state = {}
    assert not gates(state, {lesson}, set(targets[:2]))[0]["unlocked"]
    chapter(state, "quiz", "p01", -1)
    assert gates(state, {lesson}, set(targets[:3]))[0]["unlocked"]
    assert "quiz" not in state
    assert gates(state, set(), set())[0]["unlocked"]
    assert not gates(state, set(), set())[1]["ready"]


def test_all_cast_paths_and_story_nodes():
    from app.services.exchange import CAST, script
    for cast in CAST.values():
        for question in ("food", "lake"):
            for key in ("p01", "a01"):
                nodes = script(key, {"cast": cast, "question": question})
                reached = set()

                def visit(node, path):
                    assert node not in path
                    reached.add(node)
                    line = nodes[node]
                    [beat] = line["beats"]
                    assert all(all(part) for part in beat["text"])
                    for label, destination in line["choices"]:
                        assert label
                        visit(destination, path | {node})

                visit("start", set())
                assert reached == set(nodes)
                if key == "a01":
                    assert nodes["gate"]["beats"][0]["who"] == cast[1]
