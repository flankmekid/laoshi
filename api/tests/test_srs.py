from datetime import datetime, timedelta, timezone

import pytest
from fsrs import State
from pydantic import ValidationError

from app.schemas import UserSettings
from app.services import srs

NOW = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)


def new_row(word_id: int = 1) -> dict:
    return {"id": word_id, **srs.new_card(NOW)}


def apply_outcome(row: dict, outcome: srs.ReviewOutcome) -> dict:
    return {
        "id": row["id"],
        "state": outcome.state,
        "step": outcome.step,
        "stability": outcome.stability,
        "difficulty": outcome.difficulty,
        "due": outcome.due,
        "last_review": outcome.last_review,
        "reps": outcome.reps,
        "lapses": outcome.lapses,
        "last_rating": outcome.last_rating,
    }


def test_new_card_is_due_now_and_learning():
    state = srs.new_card(NOW)
    assert state["state"] == State.Learning
    assert state["due"] == NOW
    assert state["stability"] is None
    assert state["reps"] == 0
    assert state["lapses"] == 0
    assert state["last_rating"] is None


@pytest.mark.parametrize("rating", [1, 2, 3, 4])
def test_rating_moves_due_forward_and_counts_review(rating):
    out = srs.apply_review(new_row(), rating, NOW)
    assert out.due > NOW
    assert out.last_review == NOW
    assert out.reps == 1
    assert out.last_rating == rating
    assert out.scheduled_days > 0
    assert out.elapsed_days == 0
    assert out.stability is not None and out.stability > 0


def test_better_first_ratings_schedule_later():
    dues = [
        srs.apply_review(new_row(i), rating, NOW).due
        for i, rating in enumerate([1, 2, 3, 4], start=1)
    ]
    assert dues[0] < dues[1] <= dues[2] < dues[3]


def test_easy_on_new_card_graduates_to_review_state():
    out = srs.apply_review(new_row(), 4, NOW)
    assert out.state == State.Review
    assert out.due - NOW >= timedelta(days=1)


def test_again_after_review_is_a_lapse():
    first = srs.apply_review(new_row(), 4, NOW)
    assert first.state == State.Review
    later = first.due + timedelta(days=1)
    second = srs.apply_review(apply_outcome(new_row(), first), 1, later)
    assert second.lapses == 1
    assert second.reps == 2
    assert second.state == State.Relearning
    assert second.due > later


def test_elapsed_days_uses_last_review():
    first = srs.apply_review(new_row(), 3, NOW)
    later = NOW + timedelta(days=3)
    second = srs.apply_review(apply_outcome(new_row(), first), 3, later)
    assert second.elapsed_days == pytest.approx(3.0)

def test_invalid_rating_is_rejected():
    with pytest.raises(ValueError):
        srs.apply_review(new_row(), 5, NOW)


def test_preview_intervals_are_computed_by_the_scheduler():
    preview = srs.preview_intervals(new_row(), NOW)
    assert preview["1"] == 60
    assert preview["3"] == 600
    assert preview["1"] < preview["2"] < preview["3"] < preview["4"]
    for rating in (1, 2, 3, 4):
        actual = srs.apply_review(new_row(), rating, NOW)
        assert (actual.due - NOW).total_seconds() == preview[str(rating)]


def test_custom_learning_steps_change_preview_and_saved_due():
    settings = {"learning_steps": "2m 20m"}
    preview = srs.preview_intervals(new_row(), NOW, settings)
    assert preview["1"] == 120
    assert preview["2"] == 660  # midpoint between the two steps
    assert preview["3"] == 1200

    again = srs.apply_review(new_row(), 1, NOW, settings=settings)
    good = srs.apply_review(new_row(), 3, NOW, settings=settings)
    assert again.due - NOW == timedelta(minutes=2)
    assert good.due - NOW == timedelta(minutes=20)


def test_empty_learning_steps_graduates_a_new_card_immediately():
    out = srs.apply_review(new_row(), 3, NOW, settings={"learning_steps": ""})
    assert out.state == State.Review
    assert out.due > NOW


def test_learning_steps_are_validated_and_normalized():
    assert UserSettings(learning_steps="1m, 10m").learning_steps == "1m 10m"
    assert UserSettings(learning_steps="90s").learning_steps == "90s"
    with pytest.raises(ValidationError):
        UserSettings(learning_steps="10x")
    with pytest.raises(ValidationError):
        UserSettings(learning_steps="0m")
