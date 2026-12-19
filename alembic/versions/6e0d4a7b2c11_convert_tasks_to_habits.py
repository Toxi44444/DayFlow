"""convert tasks to habits

Revision ID: 6e0d4a7b2c11
Revises: ee9f500969d2
Create Date: 2026-12-18 20:46:37.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6e0d4a7b2c11"
down_revision: Union[str, Sequence[str], None] = "ee9f500969d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.rename_table("tasks", "habits")

    with op.batch_alter_table("habits") as batch_op:
        batch_op.drop_column("is_completed")
        batch_op.add_column(
            sa.Column(
                "is_active",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )

    op.create_table(
        "habit_completions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("habit_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("habit_id", "date", name="uq_habit_completion_date"),
    )


def downgrade() -> None:
    op.drop_table("habit_completions")

    with op.batch_alter_table("habits") as batch_op:
        batch_op.drop_column("is_active")
        batch_op.add_column(
            sa.Column(
                "is_completed",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )

    op.rename_table("habits", "tasks")
