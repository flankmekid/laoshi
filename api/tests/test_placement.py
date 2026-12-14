import random
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.schemas import PlacementAnswerIn, UserSettings
from app.services.placement import (
    PlacementState,
    SEEN_STABILITY_DAYS,
    build_placement_item,
    initial_state,
    new_word_start_band,
    placement_plan,
    placement_seen_fields,
    record_answer,
)
from app.services.prompts import mode_onboarding_greeting


def test_onboarding_settings_defaults():
    settings = UserSettings()
    assert settings.onboarding_step == "theme"
    assert settings.onboarding_completed is False
    assert settings.placement_band == 0
    assert UserSettings(placement_band=3).placement_band == 3
    with pytest.raises(ValidationError):
        UserSettings(placement_band=8)


def test_three_correct_in_a_row_moves_up_one_band():
    state = initial_state()
    for word_id in (1, 2, 3):
        state, finished = record_answer(state, word_id=word_id, correct=True)
        assert finished is False
    assert state.band == 2
    assert state.highest_passed == 1
    assert state.streak == 0
    assert state.wrongs == 0


def test_two_wrong_in_a_band_stops_and_keeps_the_highest_passed_band():
    state = initial_state()
    for word_id in (1, 2, 3):
        state, _ = record_answer(state, word_id=word_id, correct=True)
    # Wrong answers in the failed band may be separated by a correct one.
    state, finished = record_answer(state, word_id=4, correct=False)
    assert finished is False
    state, finished = record_answer(state, word_id=5, correct=True)
    assert finished is False
    state, finished = record_answer(state, word_id=6, correct=False)
    assert finished is True
    assert state.highest_passed == 1
    assert state.wrongs == 2


def test_failing_hsk_1_passes_no_band():
    state = initial_state()
    state, finished = record_answer(state, word_id=1, correct=False)
    assert finished is False
    state, finished = record_answer(state, word_id=2, correct=False)
    assert finished is True
    assert state.highest_passed == 0


def test_test_stops_after_25_items():
    state = PlacementState(band=2, streak=0, wrongs=0, answered=24, highest_passed=1)
    state, finished = record_answer(state, word_id=10, correct=True)
    assert finished is True
    assert state.answered == 25
    assert state.highest_passed == 1


def test_next_new_words_start_at_the_first_unpassed_band():
    assert new_word_start_band(None) == 1
    assert new_word_start_band(0) == 1
    assert new_word_start_band(2) == 3
    assert new_word_start_band(7) == 8


def test_placement_seen_cards_have_a_seven_day_first_interval():
    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    fields = placement_seen_fields(now)
    assert fields["state"] == 2
    assert fields["stability"] == SEEN_STABILITY_DAYS == 7
    assert fields["due"] == now + timedelta(days=7)
    assert fields["last_review"] == now
    assert fields["reps"] == 1
    assert fields["added_from"] == "placement"


def test_placement_plan_never_overwrites_a_word_with_a_review_log():
    rows = [
        {"word_id": 1, "user_word_id": 10, "reps": 3, "has_review_log": True},
        # Even a card with no reps but a stale review log is protected.
        {"word_id": 2, "user_word_id": 11, "reps": 0, "has_review_log": True},
        {"word_id": 3, "user_word_id": None, "reps": 0, "has_review_log": False},
        {"word_id": 4, "user_word_id": 12, "reps": 0, "has_review_log": False},
        # A card with progress but no log is also left alone.
        {"word_id": 5, "user_word_id": 13, "reps": 1, "has_review_log": False},
    ]
    inserts, updates, skipped = placement_plan(rows)
    assert inserts == [3]
    assert [row["user_word_id"] for row in updates] == [12]
    assert skipped == 3


def _word(index: int, band: int = 1) -> dict:
    return {
        "id": index,
        "hanzi": f"词{index}",
        "pinyin": f"cí{index}",
        "meanings": [f"word {index}"],
        "hsk_band": band,
    }


def test_placement_items_are_generated_from_the_database_pool():
    pool = [_word(index) for index in range(1, 9)]
    rng = random.Random(4)
    meaning = build_placement_item(0, pool, (), rng, listening=False)
    reading = build_placement_item(1, pool, (), rng, listening=False)
    listening = build_placement_item(2, pool, (), rng, listening=True)
    assert meaning["type"] == "meaning"
    assert reading["type"] == "reading"
    assert listening["type"] == "listening"
    assert meaning["word_id"] in {row["id"] for row in pool}
    assert len(meaning["choices"]) == 4
    assert "answer_index" in meaning


def test_placement_item_generation_stops_when_every_word_was_asked():
    pool = [_word(index) for index in range(1, 9)]
    asked = tuple(row["id"] for row in pool)
    assert build_placement_item(0, pool, asked, random.Random(1), listening=False) is None


def test_placement_answer_contract():
    assert PlacementAnswerIn(answer=0).answer == 0
    assert PlacementAnswerIn(answer=3).answer == 3


def test_onboarding_greeting_prompt_uses_the_student_name_and_level():
    text = mode_onboarding_greeting(name="Mara", band_label="3")
    assert "Mara" in text
    assert "HSK 3" in text
    assert "translation" in text
