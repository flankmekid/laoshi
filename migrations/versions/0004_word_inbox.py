"""word_inbox

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-08
"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "word_inbox",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("hanzi", sa.String(64), nullable=False),
        sa.Column("pinyin", sa.String(128), nullable=False),
        sa.Column("english", sa.Text(), nullable=False),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("sessions.id", ondelete="SET NULL"),
                  nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_word_inbox_hanzi", "word_inbox", ["hanzi"])
    op.create_index("ix_word_inbox_status", "word_inbox", ["status"])


def downgrade() -> None:
    op.drop_table("word_inbox")
