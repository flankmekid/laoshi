"""words, cards, reviews

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-08
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "words",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("hanzi", sa.String(64), nullable=False),
        sa.Column("pinyin", sa.String(128), nullable=False),
        sa.Column("pinyin_plain", sa.String(128), nullable=False),
        sa.Column("english", sa.Text(), nullable=False),
        sa.Column("hsk_level", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("hanzi", "pinyin", name="uq_words_hanzi_pinyin"),
    )
    op.create_index("ix_words_hanzi", "words", ["hanzi"])
    op.create_index("ix_words_pinyin_plain", "words", ["pinyin_plain"])
    op.create_index("ix_words_hsk_level", "words", ["hsk_level"])

    op.create_table(
        "cards",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("word_id", sa.Integer(), sa.ForeignKey("words.id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("fsrs_state", sa.JSON(), nullable=False),
        sa.Column("due_at", sa.DateTime(), nullable=False),
        sa.Column("last_review_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_cards_due_at", "cards", ["due_at"])
    op.create_index("ix_cards_last_review_at", "cards", ["last_review_at"])

    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("card_id", sa.Integer(), sa.ForeignKey("cards.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(), nullable=False),
        sa.Column("elapsed_ms", sa.Integer(), nullable=True),
    )
    op.create_index("ix_reviews_card_id", "reviews", ["card_id"])
    op.create_index("ix_reviews_reviewed_at", "reviews", ["reviewed_at"])


def downgrade() -> None:
    op.drop_table("reviews")
    op.drop_table("cards")
    op.drop_table("words")
