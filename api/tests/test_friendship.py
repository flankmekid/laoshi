import re
from pathlib import Path
from uuid import uuid4

from app.services.content import lesson_scene
from app.services.friendship import guidance, progress
from app.services.prompts import MANNER_PRESETS, is_yue, mode_chat
from tests.test_chat import new_chat, send


def test_stages_and_custom_personas():
    assert progress(4)["level"] == 1
    assert progress(5)["stories"][0]["available"]
    assert not progress(14)["stories"][1]["available"]
    assert progress(15)["stories"][1]["available"]
    assert progress(150)["next"] is None
    assert not progress(150, custom=True)["stories"]
    assert "formal" in guidance(progress(150), "reserved")
    assert "important Mandarin mistake" in mode_chat()
    assert "important Mandarin mistake" not in mode_chat(inline_corrections=False)


def test_choosing_a_manner_keeps_yue():
    web = Path(__file__).resolve().parents[2] / "web/src/lib/personality.ts"
    assert set(re.findall(r"text: '(.+)'", web.read_text("utf8"))) == MANNER_PRESETS
    assert is_yue({"personality": ""})
    assert all(is_yue({"personality": preset}) for preset in MANNER_PRESETS)
    assert not is_yue({"personality": "A retired pirate."})


async def test_chat_credit_cap_retries_deletion_and_story_unlock(client):
    chat = await new_chat(client)
    endpoint = "/api/friendship"
    story = endpoint + "/stories/0"
    assert (await client.post(story)).status_code == 404
    turn = str(uuid4())
    for _ in range(2):
        await send(client, chat, "Do you like tea?", turn)
    assert (await client.get(endpoint)).json()["points"] == 1
    for i in range(5):
        await send(client, chat, f"I'll try tea number {i}.")
    assert (await client.get(endpoint)).json()["points"] == 5
    assert (await client.delete(f"/api/sessions/{chat}?forget=true")).is_success
    response = await client.post(story)
    assert response.status_code == 201, response.text
    session = response.json()["session"]
    assert session["meta"]["story_id"] == 0
    assert (await client.get(endpoint)).json()["points"] == 5


async def test_live_practice_uses_authored_lesson_and_no_free_point(client):
    endpoint = "/api/chats/roleplay"
    assert (await client.post(endpoint, json={"lesson_id": "missing"})).status_code == 404
    response = await client.post(endpoint, json={
        "lesson_id": "ordering-food", "category": "travel", "topic": "wrong scene",
    })
    assert response.status_code == 201, response.text
    data = response.json()
    scenario = data["session"]["meta"]["scenario"]
    assert scenario["id"] == "lesson:ordering-food"
    assert scenario["setting"] == lesson_scene("ordering-food")["setting"]
    assert scenario["category"] == "food"
    await client.get(f"/api/turns/{data['turn_id']}")
    assert (await client.get("/api/friendship")).json()["points"] == 0
