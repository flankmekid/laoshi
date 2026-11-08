"""FSRS scheduling and the review queue.

Uses py-fsrs (FSRS-6, default parameters). The full py-fsrs card is stored as
JSON in cards.fsrs_state; cards.due_at and cards.last_review_at mirror it so the
queue can be queried with plain SQL.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from fsrs import Card as FsrsCard
from fsrs import Rating, Scheduler
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Card, Review, Word
from app.timeutil import humanize_interval, study_day_start, to_aware, to_naive, utcnow

# Learning cards due within this window are shown early once nothing else is left,
# so a session does not end with "come back in 8 minutes".
LEARN_AHEAD = timedelta(minutes=20)

RATINGS = [
    (Rating.Again, "Again"),
    (Rating.Hard, "Hard"),
    (Rating.Good, "Good"),
    (Rating.Easy, "Easy"),
]

# Fuzzing spreads long intervals a little so cards imported together do not stay bunched.
_scheduler = Scheduler()


def new_card(now: datetime | None = None) -> Card:
    now = now or utcnow()
    fc = FsrsCard(due=to_aware(now))
    return Card(fsrs_state=fc.to_dict(), due_at=now, last_review_at=None)


def _load(card: Card) -> FsrsCard:
    return FsrsCard.from_dict(card.fsrs_state)


def preview(card: Card, now: datetime | None = None) -> list[tuple[int, str, str]]:
    """(rating value, label, next interval) for each rating button."""
    now_a = to_aware(now or utcnow())
    out = []
    for rating, label in RATINGS:
        nxt, _ = _scheduler.review_card(_load(card), rating, now_a)
        out.append((int(rating), label, humanize_interval(nxt.due - now_a)))
    return out


def rate(db: Session, card: Card, rating: int, *, elapsed_ms: int | None = None,
         now: datetime | None = None) -> Card:
    """Apply a rating, store the new FSRS state and log the review."""
    now = now or utcnow()
    fc, _log = _scheduler.review_card(_load(card), Rating(rating), to_aware(now))
    card.fsrs_state = fc.to_dict()
    card.due_at = to_naive(fc.due)
    card.last_review_at = now
    if elapsed_ms is not None:
        elapsed_ms = max(0, min(elapsed_ms, 3_600_000))
    db.add(Review(card_id=card.id, rating=int(rating), reviewed_at=now, elapsed_ms=elapsed_ms))
    db.commit()
    return card


def new_cards_started_today(db: Session, now: datetime | None = None) -> int:
    """Cards whose first-ever review falls in the current study day."""
    day_start = study_day_start(now or utcnow())
    first = (select(Review.card_id, func.min(Review.reviewed_at).label("first"))
             .group_by(Review.card_id).subquery())
    return db.scalar(select(func.count()).select_from(first).where(first.c.first >= day_start)) or 0


@dataclass
class QueueCounts:
    due: int       # seen before and due now
    new: int       # new cards still allowed today
    learning: int  # due within the learn-ahead window, shown once nothing else is left

    @property
    def total(self) -> int:
        return self.due + self.new


def counts(db: Session, daily_new_limit: int, now: datetime | None = None) -> QueueCounts:
    now = now or utcnow()
    seen = Card.last_review_at.is_not(None)
    due = db.scalar(select(func.count()).select_from(Card).where(seen, Card.due_at <= now)) or 0
    soon = db.scalar(select(func.count()).select_from(Card).where(
        seen, Card.due_at > now, Card.due_at <= now + LEARN_AHEAD)) or 0
    unseen = db.scalar(select(func.count()).select_from(Card).where(~seen)) or 0
    allowed = max(0, daily_new_limit - new_cards_started_today(db, now))
    return QueueCounts(due=due, new=min(unseen, allowed), learning=soon)


def next_card(db: Session, daily_new_limit: int, now: datetime | None = None) -> Card | None:
    """Due reviews first (oldest due first), then new cards within today's limit
    (lowest HSK level first, then import order), then learning cards due soon."""
    now = now or utcnow()
    seen = Card.last_review_at.is_not(None)
    base = select(Card).options(joinedload(Card.word))

    card = db.scalars(base.where(seen, Card.due_at <= now).order_by(Card.due_at).limit(1)).first()
    if card:
        return card

    if daily_new_limit - new_cards_started_today(db, now) > 0:
        card = db.scalars(
            base.join(Word).where(~seen)
            .order_by(Word.hsk_level.is_(None), Word.hsk_level, Card.id).limit(1)
        ).first()
        if card:
            return card

    return db.scalars(base.where(seen, Card.due_at <= now + LEARN_AHEAD)
                      .order_by(Card.due_at).limit(1)).first()


def due_soon(db: Session, limit: int = 8, now: datetime | None = None) -> list[Card]:
    """Seen cards that are due now or within a day, most overdue first. Fed to the tutor
    so it can reuse words David is reviewing."""
    now = now or utcnow()
    return list(db.scalars(
        select(Card).options(joinedload(Card.word))
        .where(Card.last_review_at.is_not(None), Card.due_at <= now + timedelta(days=1))
        .order_by(Card.due_at).limit(limit)
    ))
