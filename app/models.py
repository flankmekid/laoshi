"""ORM models. All datetimes are stored as naive UTC."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.timeutil import utcnow


class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)


class Word(Base):
    __tablename__ = "words"
    __table_args__ = (UniqueConstraint("hanzi", "pinyin", name="uq_words_hanzi_pinyin"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    hanzi: Mapped[str] = mapped_column(String(64), index=True)
    pinyin: Mapped[str] = mapped_column(String(128))
    # Toneless, spaceless, lowercase pinyin for search ("nihao" finds "nǐ hǎo").
    pinyin_plain: Mapped[str] = mapped_column(String(128), index=True)
    english: Mapped[str] = mapped_column(Text)
    hsk_level: Mapped[int | None] = mapped_column(Integer, index=True)
    source: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    card: Mapped["Card | None"] = relationship(back_populates="word", uselist=False,
                                               cascade="all, delete-orphan")


class Card(Base):
    __tablename__ = "cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id", ondelete="CASCADE"), unique=True)
    # Full py-fsrs Card.to_dict(); due_at / last_review_at are copies for querying.
    fsrs_state: Mapped[dict] = mapped_column(JSON)
    due_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    last_review_at: Mapped[datetime | None] = mapped_column(DateTime, index=True)

    word: Mapped[Word] = relationship(back_populates="card")
    reviews: Mapped[list["Review"]] = relationship(back_populates="card",
                                                   cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int] = mapped_column(Integer)  # 1 Again, 2 Hard, 3 Good, 4 Easy
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    elapsed_ms: Mapped[int | None] = mapped_column(Integer)

    card: Mapped[Card] = relationship(back_populates="reviews")
