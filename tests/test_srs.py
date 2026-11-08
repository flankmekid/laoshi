"""FSRS scheduling and review-queue logic."""

from datetime import datetime, timedelta

import pytest

from app import srs
from app.models import Card, Review, Word
from app.timeutil import humanize_interval, study_day_start

# A fixed "now" well away from the 04:00 rollover in any European timezone.
NOW = datetime(2026, 3, 10, 12, 0, 0)


def add_word(db, hanzi="你好", level=1, now=NOW) -> Card:
    w = Word(hanzi=hanzi, pinyin="x", pinyin_plain="x", english="e", hsk_level=level, source="t")
    w.card = srs.new_card(now)
    db.add(w)
    db.commit()
    return w.card


def test_new_card_is_unseen_and_due_now(db):
    card = add_word(db)
    assert card.last_review_at is None
    assert card.due_at == NOW
    assert card.fsrs_state["state"] == 1  # Learning


@pytest.mark.parametrize("rating", [1, 2, 3, 4])
def test_rate_moves_due_forward_and_logs_review(db, rating):
    card = add_word(db)
    srs.rate(db, card, rating, elapsed_ms=4200, now=NOW)
    assert card.last_review_at == NOW
    assert card.due_at > NOW
    assert card.fsrs_state["stability"] is not None
    reviews = db.query(Review).all()
    assert [(r.rating, r.elapsed_ms, r.reviewed_at) for r in reviews] == [(rating, 4200, NOW)]


def test_better_ratings_give_longer_intervals(db):
    dues = []
    for i, rating in enumerate([1, 2, 3, 4]):
        card = add_word(db, hanzi=f"字{i}")
        srs.rate(db, card, rating, now=NOW)
        dues.append(card.due_at)
    assert dues[0] <= dues[1] <= dues[2] < dues[3]


def test_easy_on_new_card_graduates_to_days(db):
    card = add_word(db)
    srs.rate(db, card, 4, now=NOW)
    assert card.due_at - NOW >= timedelta(days=1)
    assert card.fsrs_state["state"] == 2  # Review


def test_again_after_review_relearns_soon(db):
    card = add_word(db)
    srs.rate(db, card, 4, now=NOW)  # graduate
    later = card.due_at
    srs.rate(db, card, 1, now=later)  # forgot it
    assert card.due_at - later <= timedelta(minutes=10)
    assert card.fsrs_state["state"] == 3  # Relearning


def test_state_survives_db_roundtrip(db):
    card = add_word(db)
    srs.rate(db, card, 3, now=NOW)
    state = dict(card.fsrs_state)
    db.expire_all()
    reloaded = db.get(Card, card.id)
    assert reloaded.fsrs_state == state
    # And it can be rated again from the stored JSON.
    srs.rate(db, reloaded, 3, now=reloaded.due_at)
    assert reloaded.due_at > NOW


def test_elapsed_ms_is_clamped(db):
    card = add_word(db)
    srs.rate(db, card, 3, elapsed_ms=-5, now=NOW)
    srs.rate(db, card, 3, elapsed_ms=10**9, now=card.due_at)
    assert [r.elapsed_ms for r in db.query(Review).order_by(Review.id)] == [0, 3_600_000]


def test_preview_lists_four_buttons_without_changing_card(db):
    card = add_word(db)
    before = dict(card.fsrs_state)
    buttons = srs.preview(card, now=NOW)
    assert [b[1] for b in buttons] == ["Again", "Hard", "Good", "Easy"]
    assert all(b[2] for b in buttons)
    assert card.fsrs_state == before


def test_queue_order_due_then_new_by_level(db):
    hsk2 = add_word(db, "二", level=2)
    hsk1 = add_word(db, "一", level=1)
    reviewed = add_word(db, "复", level=3)
    srs.rate(db, reviewed, 4, now=NOW - timedelta(days=30))  # long overdue now

    assert srs.next_card(db, 10, now=NOW).id == reviewed.id
    srs.rate(db, reviewed, 4, now=NOW)
    assert srs.next_card(db, 10, now=NOW).id == hsk1.id
    srs.rate(db, hsk1, 4, now=NOW)
    assert srs.next_card(db, 10, now=NOW).id == hsk2.id


def test_daily_new_limit(db):
    for i in range(5):
        add_word(db, f"字{i}")
    assert srs.counts(db, 2, now=NOW).new == 2
    for _ in range(2):
        srs.rate(db, srs.next_card(db, 2, now=NOW), 4, now=NOW)  # Easy: graduates for days
    assert srs.new_cards_started_today(db, now=NOW) == 2
    assert srs.counts(db, 2, now=NOW).new == 0
    assert srs.next_card(db, 2, now=NOW) is None
    # Next study day the quota resets.
    tomorrow = NOW + timedelta(days=1)
    assert srs.counts(db, 2, now=tomorrow).new == 2


def test_learning_card_shown_early_when_nothing_else(db):
    card = add_word(db)
    srs.rate(db, card, 1, now=NOW)  # Again: back in ~1 minute
    assert card.due_at > NOW
    c = srs.counts(db, 0, now=NOW)
    assert (c.due, c.new, c.learning) == (0, 0, 1)
    assert srs.next_card(db, 0, now=NOW).id == card.id


def test_nothing_due(db):
    card = add_word(db)
    srs.rate(db, card, 4, now=NOW)
    assert srs.next_card(db, 0, now=NOW) is None


def test_study_day_rolls_over_at_4am_local():
    start = study_day_start(NOW)
    assert start <= NOW < start + timedelta(days=1)


@pytest.mark.parametrize("delta,text", [
    (timedelta(seconds=30), "1m"), (timedelta(minutes=10), "10m"),
    (timedelta(hours=5), "5h"), (timedelta(days=3), "3d"),
    (timedelta(days=60), "2mo"), (timedelta(days=730), "2y"),
])
def test_humanize_interval(delta, text):
    assert humanize_interval(delta) == text
