"""add profile daily fortune and news tables

Revision ID: 5d4c8f1a9b20
Revises: 6e0d4a7b2c11
Create Date: 2026-12-18 21:44:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5d4c8f1a9b20"
down_revision: Union[str, Sequence[str], None] = "6e0d4a7b2c11"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=True),
        sa.Column("birth_date", sa.Date(), nullable=True),
        sa.Column("interests", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "daily_fortunes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("zodiac_sign", sa.String(length=30), nullable=False),
        sa.Column("horoscope", sa.Text(), nullable=False),
        sa.Column("tarot_card", sa.String(length=100), nullable=False),
        sa.Column("tarot_meaning", sa.Text(), nullable=False),
        sa.Column("dice", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", name="uq_daily_fortune_date"),
    )
    op.create_table(
        "news_articles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("url", sa.String(length=1000), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("url", name="uq_news_article_url"),
    )
    op.create_table(
        "news_feedback",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("article_id", sa.Integer(), nullable=False),
        sa.Column("rating", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(["article_id"], ["news_articles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("article_id", name="uq_news_feedback_article"),
    )


def downgrade() -> None:
    op.drop_table("news_feedback")
    op.drop_table("news_articles")
    op.drop_table("daily_fortunes")
    op.drop_table("profiles")
