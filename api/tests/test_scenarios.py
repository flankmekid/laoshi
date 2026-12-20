import random

from app.schemas import ScenarioDraft
from app.services.prompts import mode_chat, mode_roleplay_opening, mode_scenario_custom, mode_scenario_pool
from app.services.scenarios import (
    FIXED_CATEGORIES,
    POOL_REFILL_THRESHOLD,
    clean_scenario_draft,
    eligible_scenarios,
    pick_scenario,
    resolve_category,
    scenario_public,
    scenario_score,
)


def scenario(identifier: str, band: int = 1, words: list[str] | None = None) -> dict:
    return {
        "id": identifier,
        "category": "food",
        "setting": f"Setting {identifier}",
        "laoshi_role": "waiter",
        "user_role": "customer",
        "goal": "Order food",
        "key_words": words or [],
        "hsk_band": band,
        "source": "seed",
    }


def test_categories_are_resolved_from_explicit_values_and_topic_names():
    assert resolve_category("food", None) == "food"
    assert resolve_category(None, "Food") == "food"
    assert resolve_category(None, "Daily vocabulary") == "daily"
    assert resolve_category(None, "My weekend") == "custom"


def test_scenarios_are_filtered_to_the_users_level_and_recent_ids():
    rows = [scenario("a", 1), scenario("b", 3), scenario("c", 1)]
    eligible = eligible_scenarios(rows, 2, ["c"])
    assert [row["id"] for row in eligible] == ["a"]


def test_due_or_new_key_words_are_preferred():
    rows = [
        scenario("plain", 1, ["水果", "苹果"]),
        scenario("due", 1, ["面条", "碗"]),
    ]
    assert scenario_score(rows[1], {"面条"}) == 1
    chosen = pick_scenario(rows, {"面条", "碗"}, random.Random(1))
    assert chosen["id"] == "due"


def test_generated_drafts_above_the_users_band_are_filtered_out():
    high = ScenarioDraft(
        setting="Office meeting",
        laoshi_role="manager",
        user_role="employee",
        goal="Discuss a project",
        key_words=["项目", "会议"],
        hsk_band=5,
    )
    assert clean_scenario_draft(high, 2) is None
    fit = ScenarioDraft(
        setting="Noodle shop",
        laoshi_role="waiter",
        user_role="customer",
        goal="Order noodles",
        key_words=["面条", "碗"],
        hsk_band=2,
    )
    cleaned = clean_scenario_draft(fit, 2)
    assert cleaned is not None
    assert cleaned["setting"] == "Noodle shop"
    assert cleaned["key_words"] == ["面条", "碗"]


def test_scenario_public_has_the_full_structure():
    result = scenario_public(scenario("a", 1, ["面条"]))
    assert result["setting"] == "Setting a"
    assert result["laoshi_role"] == "waiter"
    assert result["user_role"] == "customer"
    assert result["goal"] == "Order food"
    assert result["key_words"] == ["面条"]


def test_chat_prompts_include_the_roleplay_scene_and_quick_tip_rule():
    scene = scenario_public(scenario("a", 1, ["面条"]))
    chat = mode_chat(topic="food", inline_corrections=True, scenario=scene)
    assert "Setting: Setting a" in chat
    assert "You are: waiter" in chat
    assert "The student is: customer" in chat
    assert "quick tip:" in chat
    opening = mode_roleplay_opening(topic="food", scenario=scene)
    assert "Open in your role" in opening
    assert "one or two easy sentences" in opening
    assert "quick tip:" in opening


def test_scenario_generation_prompts_ask_for_the_same_structure():
    pool = mode_scenario_pool(category="food", level=2, count=8, existing=["Noodle shop"])
    assert "8 short roleplay scenarios" in pool
    assert "laoshi_role" in pool
    assert "user_role" in pool
    assert "key_words" in pool
    assert "HSK 2" in pool
    custom = mode_scenario_custom(topic="buying tea", level=2)
    assert "buying tea" in custom
    assert "HSK 2" in custom
    assert "laoshi_role" in custom


async def test_every_category_has_enough_authored_beginner_scenes(conn):
    cur = await conn.execute(
        "select category, count(*) as n from chat_scenarios "
        "where user_id is null and hsk_band = 1 group by category"
    )
    counts = {row["category"]: row["n"] for row in await cur.fetchall()}
    assert set(counts) == set(FIXED_CATEGORIES)
    # Below this a beginner would wait for generated scenes on their first visit.
    assert min(counts.values()) >= POOL_REFILL_THRESHOLD
