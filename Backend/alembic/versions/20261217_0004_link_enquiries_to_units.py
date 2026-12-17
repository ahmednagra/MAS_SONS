"""link enquiries to units

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-17 09:11:33.357897+00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('buyback_leads', sa.Column('location', sa.Text(), nullable=True))
    op.add_column('buyback_leads', sa.Column('is_movable', sa.Boolean(), nullable=True))
    op.add_column('buyback_leads', sa.Column('unit_id', sa.BigInteger(), nullable=True))
    op.add_column('buyback_leads', sa.Column('submission_id', sa.UUID(), nullable=True))
    op.create_index('idx_buyback_leads_created', 'buyback_leads', ['created_at'], unique=False)
    op.create_index('uq_buyback_leads_submission', 'buyback_leads', ['submission_id'], unique=True)
    op.create_index('uq_buyback_leads_unit', 'buyback_leads', ['unit_id'], unique=True)
    op.create_foreign_key('buyback_leads_unit_id_fkey', 'buyback_leads', 'units', ['unit_id'], ['id'])


def downgrade() -> None:
    op.drop_constraint('buyback_leads_unit_id_fkey', 'buyback_leads', type_='foreignkey')
    op.drop_index('uq_buyback_leads_unit', table_name='buyback_leads')
    op.drop_index('uq_buyback_leads_submission', table_name='buyback_leads')
    op.drop_index('idx_buyback_leads_created', table_name='buyback_leads')
    op.drop_column('buyback_leads', 'submission_id')
    op.drop_column('buyback_leads', 'unit_id')
    op.drop_column('buyback_leads', 'is_movable')
    op.drop_column('buyback_leads', 'location')
