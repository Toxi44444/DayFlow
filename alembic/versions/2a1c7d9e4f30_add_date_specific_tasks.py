"""add date-specific tasks

Revision ID: 2a1c7d9e4f30
Revises: 5d4c8f1a9b20
Create Date: 2026-12-18 22:56:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2a1c7d9e4f30"
down_revision: Union[str, Sequence[str], None] = "5d4c8f1a9b20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "daily_tasks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(length=255), nullable=True),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_daily_tasks_scheduled_date"),
        "daily_tasks",
        ["scheduled_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_daily_tasks_scheduled_date"), table_name="daily_tasks")
    op.drop_table("daily_tasks")
