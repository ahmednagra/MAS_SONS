"""Unit lifecycle: full set of statuses, plus a history of every change.

in_stock becomes available. sourcing has no equivalent and becomes draft, which hides it.
The release before this one looks for in_stock, so deploy this with the service stopped
(scripts/deploy.sh does).

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_STATUSES = (
    "status IN ('offered','valued','declined','purchased','draft',"
    "'available','reserved','sold','unavailable','archived')"
)


def upgrade() -> None:
    op.create_table(
        'unit_status_history',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('unit_id', sa.BigInteger(), nullable=False),
        sa.Column('from_status', sa.Text(), nullable=False),
        sa.Column('to_status', sa.Text(), nullable=False),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('changed_by', sa.BigInteger(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['changed_by'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['unit_id'], ['units.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_unit_status_history_unit', 'unit_status_history', ['unit_id', 'id'])

    op.drop_constraint('ck_units_status', 'units', type_='check')
    op.execute("UPDATE units SET status = 'available' WHERE status = 'in_stock'")
    op.execute("UPDATE units SET status = 'draft' WHERE status = 'sourcing'")
    op.create_check_constraint('ck_units_status', 'units', NEW_STATUSES)
    op.alter_column('units', 'status', server_default='draft')

    op.drop_index('idx_units_price', table_name='units')
    op.create_index(
        'idx_units_price', 'units', ['price_usd'],
        postgresql_where=sa.text("deleted_at IS NULL AND status IN ('available','reserved')"),
    )


def downgrade() -> None:
    # The older release shows every live unit to buyers, so never hand it one they must not see.
    private = op.get_bind().execute(sa.text(
        "SELECT count(*) FROM units WHERE deleted_at IS NULL AND status NOT IN ('available','reserved','sold')"
    )).scalar_one()
    if private:
        raise RuntimeError(f"{private} unpublished unit(s) would become public on the older release; not downgrading")
    op.drop_index('idx_units_price', table_name='units')
    op.drop_constraint('ck_units_status', 'units', type_='check')
    op.execute("UPDATE units SET status = 'in_stock' WHERE status <> 'sold'")
    op.create_check_constraint('ck_units_status', 'units', "status IN ('in_stock','sold','sourcing')")
    op.alter_column('units', 'status', server_default='in_stock')
    op.create_index(
        'idx_units_price', 'units', ['price_usd'],
        postgresql_where=sa.text("deleted_at IS NULL AND status = 'in_stock'"),
    )
    op.drop_index('idx_unit_status_history_unit', table_name='unit_status_history')
    op.drop_table('unit_status_history')
