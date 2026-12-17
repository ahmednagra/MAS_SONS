"""itemised quotes, deposits and cancelled orders

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-17 18:00:00.000000+00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = '0008'
down_revision: Union[str, Sequence[str], None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PAYMENT = "payment_status IN ({})"
_ONE_LIVE = "{0} IS NOT NULL AND cancelled_at IS NULL"


def _payment_check(values: str) -> None:
    op.drop_constraint('ck_orders_payment_status', 'orders', type_='check')
    op.create_check_constraint('ck_orders_payment_status', 'orders', _PAYMENT.format(values))


def _source_indexes(where: str) -> None:
    for name, column in (('uq_orders_quote_request', 'quote_request_id'), ('uq_orders_sourcing_request', 'sourcing_request_id')):
        op.drop_index(name, table_name='orders')
        op.create_index(name, 'orders', [column], unique=True, postgresql_where=sa.text(where.format(column)))


def upgrade() -> None:
    op.add_column('quote_requests', sa.Column('quote_items', postgresql.JSONB(), nullable=True))
    op.add_column('quote_requests', sa.Column('quote_message', sa.Text(), nullable=True))
    op.add_column('quote_requests', sa.Column('quote_valid_until', sa.Date(), nullable=True))
    op.add_column('quote_requests', sa.Column('quoted_by', sa.BigInteger(), nullable=True))
    op.add_column('quote_requests', sa.Column('close_reason', sa.Text(), nullable=True))
    op.add_column('quote_requests', sa.Column('sourcing_request_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key('quote_requests_quoted_by_fkey', 'quote_requests', 'users', ['quoted_by'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('quote_requests_sourcing_request_id_fkey', 'quote_requests', 'sourcing_requests', ['sourcing_request_id'], ['id'])
    op.create_index('idx_quote_requests_sourcing', 'quote_requests', ['sourcing_request_id'],
                    postgresql_where=sa.text('sourcing_request_id IS NOT NULL'))

    op.add_column('orders', sa.Column('cancelled_at', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('orders', sa.Column('cancelled_by', sa.BigInteger(), nullable=True))
    op.add_column('orders', sa.Column('cancel_reason', sa.Text(), nullable=True))
    op.create_foreign_key('orders_cancelled_by_fkey', 'orders', 'users', ['cancelled_by'], ['id'], ondelete='SET NULL')
    _payment_check("'pending_invoice','invoiced','deposit_paid','paid'")
    _source_indexes(_ONE_LIVE)
    # Two buyers can be asking for one unit, but only one of them can have paid for it.
    op.create_index('uq_orders_unit_paid', 'orders', ['unit_id'], unique=True, postgresql_where=sa.text(
        "payment_status IN ('deposit_paid','paid') AND cancelled_at IS NULL AND deleted_at IS NULL"))


def downgrade() -> None:
    if op.get_bind().execute(sa.text(
        "SELECT EXISTS (SELECT 1 FROM orders WHERE cancelled_at IS NOT NULL OR payment_status = 'deposit_paid')"
    )).scalar_one():
        raise RuntimeError("Some orders are cancelled or have a deposit, which the earlier version can't show; not downgrading")
    op.drop_index('uq_orders_unit_paid', table_name='orders')
    _source_indexes("{0} IS NOT NULL")
    _payment_check("'pending_invoice','invoiced','paid'")
    op.drop_constraint('orders_cancelled_by_fkey', 'orders', type_='foreignkey')
    for column in ('cancel_reason', 'cancelled_by', 'cancelled_at'):
        op.drop_column('orders', column)
    op.drop_index('idx_quote_requests_sourcing', table_name='quote_requests')
    op.drop_constraint('quote_requests_sourcing_request_id_fkey', 'quote_requests', type_='foreignkey')
    op.drop_constraint('quote_requests_quoted_by_fkey', 'quote_requests', type_='foreignkey')
    for column in ('sourcing_request_id', 'close_reason', 'quoted_by', 'quote_valid_until', 'quote_message', 'quote_items'):
        op.drop_column('quote_requests', column)
