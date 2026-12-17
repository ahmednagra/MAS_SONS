"""repair history must be answered

It defaulted to "no", so a unit nobody had checked was advertised as having no repair history. Now it is unknown until
staff answer it, and a unit can't be published without an answer.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-17 13:20:00.000000+00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PUBLISHED = "status NOT IN ('available','reserved') OR num_nulls({}) = 0"
_BEFORE = "body_type, year, price_usd, port, auction_grade, chassis_number, description"


def _replace_check(columns: str) -> None:
    op.drop_constraint('ck_units_published_complete', 'units', type_='check')
    op.create_check_constraint('ck_units_published_complete', 'units', _PUBLISHED.format(columns))


def upgrade() -> None:
    op.alter_column('units', 'repair_history', existing_type=sa.Boolean(), nullable=True, server_default=None)
    # No screen could set it before now, so a "no" on a unit still being bought or prepared is only the old default.
    op.execute(
        "UPDATE units SET repair_history = NULL "
        "WHERE repair_history = false AND status IN ('offered','valued','purchased','draft')"
    )
    _replace_check(f"{_BEFORE}, repair_history")


def downgrade() -> None:
    _replace_check(_BEFORE)
    op.execute("UPDATE units SET repair_history = false WHERE repair_history IS NULL")
    op.alter_column('units', 'repair_history', existing_type=sa.Boolean(), nullable=False, server_default=sa.text('false'))
