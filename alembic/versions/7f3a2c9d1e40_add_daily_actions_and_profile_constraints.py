"""add daily intentions, manual draws, and profile date constraints

Revision ID: 7f3a2c9d1e40
Revises: 2a1c7d9e4f30
Create Date: 2026-12-19 18:27:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7f3a2c9d1e40"
down_revision: Union[str, Sequence[str], None] = "2a1c7d9e4f30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("profiles") as batch_op:
        batch_op.alter_column(
            "birth_date",
            existing_type=sa.Date(),
            nullable=False,
        )
        batch_op.create_check_constraint(
            "ck_profiles_birth_date_min",
            "birth_date >= '1950-01-01'",
        )

    with op.batch_alter_table("daily_fortunes") as batch_op:
        batch_op.add_column(sa.Column("intention", sa.String(length=255), nullable=True))
        batch_op.alter_column(
            "tarot_card",
            existing_type=sa.String(length=100),
            nullable=True,
        )
        batch_op.alter_column(
            "tarot_meaning",
            existing_type=sa.Text(),
            nullable=True,
        )
        batch_op.alter_column(
            "dice",
            existing_type=sa.Integer(),
            nullable=True,
        )

    op.execute(
        "UPDATE daily_fortunes "
        "SET tarot_card = NULL, tarot_meaning = NULL, dice = NULL"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE daily_fortunes "
        "SET tarot_card = COALESCE(tarot_card, 'Солнце'), "
        "tarot_meaning = COALESCE(tarot_meaning, 'Развлекательное значение'), "
        "dice = COALESCE(dice, 1)"
    )

    with op.batch_alter_table("daily_fortunes") as batch_op:
        batch_op.drop_column("intention")
        batch_op.alter_column(
            "tarot_card",
            existing_type=sa.String(length=100),
            nullable=False,
        )
        batch_op.alter_column(
            "tarot_meaning",
            existing_type=sa.Text(),
            nullable=False,
        )
        batch_op.alter_column(
            "dice",
            existing_type=sa.Integer(),
            nullable=False,
        )

    with op.batch_alter_table("profiles") as batch_op:
        batch_op.drop_constraint("ck_profiles_birth_date_min", type_="check")
        batch_op.alter_column(
            "birth_date",
            existing_type=sa.Date(),
            nullable=True,
        )
