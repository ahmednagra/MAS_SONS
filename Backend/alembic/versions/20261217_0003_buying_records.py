"""Buying records: parties, offer/purchase/sale prices, costs and the dealer ledger.

Units may now be saved before everything about them is known, but not published until it is.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17 08:26:55.451705+00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('parties',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('kind', sa.Text(), server_default='individual', nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('contact_name', sa.Text(), nullable=True),
    sa.Column('phone', sa.Text(), nullable=True),
    sa.Column('email', postgresql.CITEXT(), nullable=True),
    sa.Column('line_id', sa.Text(), nullable=True),
    sa.Column('address', sa.Text(), nullable=True),
    sa.Column('occupation', sa.Text(), nullable=True),
    sa.Column('date_of_birth', sa.Date(), nullable=True),
    sa.Column('invoice_number', sa.Text(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("invoice_number ~ '^T[0-9]{13}$'", name='ck_parties_invoice_number'),
    sa.CheckConstraint("kind IN ('individual','company')", name='ck_parties_kind'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_parties_phone', 'parties', ['phone'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_table('ledger_entries',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('entry_type', sa.Text(), nullable=False),
    sa.Column('transaction_date', sa.Date(), nullable=False),
    sa.Column('item_type', sa.Text(), nullable=False),
    sa.Column('quantity', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('features', sa.Text(), nullable=False),
    sa.Column('party_name', sa.Text(), nullable=True),
    sa.Column('party_address', sa.Text(), nullable=True),
    sa.Column('party_occupation', sa.Text(), nullable=True),
    sa.Column('party_age', sa.SmallInteger(), nullable=True),
    sa.Column('identity_method', sa.Text(), nullable=True),
    sa.Column('price_jpy', sa.BigInteger(), nullable=True),
    sa.Column('corrects_entry_id', sa.BigInteger(), nullable=True),
    sa.Column('correction_reason', sa.Text(), nullable=True),
    sa.Column('created_by', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("entry_type = 'sale' OR num_nulls(party_name, party_address, party_occupation, identity_method, price_jpy) = 0", name='ck_ledger_entries_purchase_complete'),
    sa.CheckConstraint("entry_type IN ('purchase','sale')", name='ck_ledger_entries_type'),
    sa.CheckConstraint('(corrects_entry_id IS NULL) = (correction_reason IS NULL)', name='ck_ledger_entries_correction_reason'),
    sa.ForeignKeyConstraint(['corrects_entry_id'], ['ledger_entries.id'], ),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_ledger_entries_date', 'ledger_entries', ['transaction_date', 'id'], unique=False)
    op.create_index('idx_ledger_entries_unit', 'ledger_entries', ['unit_id'], unique=False)
    op.create_index('uq_ledger_entries_corrects', 'ledger_entries', ['corrects_entry_id'], unique=True, postgresql_where=sa.text('corrects_entry_id IS NOT NULL'))
    op.create_table('unit_costs',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('category', sa.Text(), nullable=False),
    sa.Column('amount_jpy', sa.BigInteger(), nullable=False),
    sa.Column('incurred_on', sa.Date(), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_by', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("category IN ('transport','repair','inspection','auction_fee','recycling_fee','storage','export','other')", name='ck_unit_costs_category'),
    sa.CheckConstraint('amount_jpy > 0', name='ck_unit_costs_amount_positive'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_unit_costs_unit', 'unit_costs', ['unit_id'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_table('unit_trades',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('party_id', sa.BigInteger(), nullable=True),
    sa.Column('channel', sa.Text(), nullable=True),
    sa.Column('asking_price_jpy', sa.BigInteger(), nullable=True),
    sa.Column('offer_price_jpy', sa.BigInteger(), nullable=True),
    sa.Column('purchase_price_jpy', sa.BigInteger(), nullable=True),
    sa.Column('purchased_on', sa.Date(), nullable=True),
    sa.Column('collected_on', sa.Date(), nullable=True),
    sa.Column('identity_method', sa.Text(), nullable=True),
    sa.Column('sale_price_jpy', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("channel IN ('line','phone','web','walk_in','referral','auction','other')", name='ck_unit_trades_channel'),
    sa.CheckConstraint("identity_method IN ('drivers_license','my_number_card','residence_card','other_document','signed_statement','third_party_inquiry')", name='ck_unit_trades_identity_method'),
    sa.CheckConstraint('least(asking_price_jpy, offer_price_jpy, purchase_price_jpy, sale_price_jpy) >= 0', name='ck_unit_trades_amounts_nonneg'),
    sa.ForeignKeyConstraint(['party_id'], ['parties.id'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_unit_trades_party', 'unit_trades', ['party_id'], unique=False)
    op.create_index('uq_unit_trades_unit', 'unit_trades', ['unit_id'], unique=True)
    op.alter_column('units', 'body_type',
               existing_type=sa.TEXT(),
               nullable=True)
    op.alter_column('units', 'year',
               existing_type=sa.SMALLINT(),
               nullable=True)
    op.alter_column('units', 'price_usd',
               existing_type=sa.NUMERIC(precision=12, scale=2),
               nullable=True)
    op.alter_column('units', 'port',
               existing_type=sa.TEXT(),
               nullable=True)
    op.alter_column('units', 'auction_grade',
               existing_type=sa.TEXT(),
               nullable=True)
    op.alter_column('units', 'chassis_number',
               existing_type=sa.TEXT(),
               nullable=True)
    op.alter_column('units', 'description',
               existing_type=sa.TEXT(),
               nullable=True)
    op.create_check_constraint(
        'ck_units_published_complete', 'units',
        "status NOT IN ('available','reserved') OR "
        "num_nulls(body_type, year, price_usd, port, auction_grade, chassis_number, description) = 0",
    )
    # The ledger is a legal record, so the database itself refuses to change or remove entries.
    op.execute("""
        CREATE FUNCTION ledger_entries_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'ledger_entries is append-only: add a correcting entry instead';
        END $$
    """)
    op.execute("""
        CREATE TRIGGER ledger_entries_no_change BEFORE UPDATE OR DELETE OR TRUNCATE ON ledger_entries
        FOR EACH STATEMENT EXECUTE FUNCTION ledger_entries_append_only()
    """)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT EXISTS (SELECT 1 FROM ledger_entries)")).scalar_one():
        raise RuntimeError("The dealer ledger has entries, which the law requires us to keep; not downgrading")
    op.drop_constraint('ck_units_published_complete', 'units', type_='check')
    op.alter_column('units', 'description',
               existing_type=sa.TEXT(),
               nullable=False)
    op.alter_column('units', 'chassis_number',
               existing_type=sa.TEXT(),
               nullable=False)
    op.alter_column('units', 'auction_grade',
               existing_type=sa.TEXT(),
               nullable=False)
    op.alter_column('units', 'port',
               existing_type=sa.TEXT(),
               nullable=False)
    op.alter_column('units', 'price_usd',
               existing_type=sa.NUMERIC(precision=12, scale=2),
               nullable=False)
    op.alter_column('units', 'year',
               existing_type=sa.SMALLINT(),
               nullable=False)
    op.alter_column('units', 'body_type',
               existing_type=sa.TEXT(),
               nullable=False)
    op.drop_index('uq_unit_trades_unit', table_name='unit_trades')
    op.drop_index('idx_unit_trades_party', table_name='unit_trades')
    op.drop_table('unit_trades')
    op.drop_index('idx_unit_costs_unit', table_name='unit_costs', postgresql_where=sa.text('deleted_at IS NULL'))
    op.drop_table('unit_costs')
    op.drop_index('uq_ledger_entries_corrects', table_name='ledger_entries', postgresql_where=sa.text('corrects_entry_id IS NOT NULL'))
    op.drop_index('idx_ledger_entries_unit', table_name='ledger_entries')
    op.drop_index('idx_ledger_entries_date', table_name='ledger_entries')
    op.drop_table('ledger_entries')
    op.execute('DROP FUNCTION ledger_entries_append_only()')
    op.drop_index('idx_parties_phone', table_name='parties', postgresql_where=sa.text('deleted_at IS NULL'))
    op.drop_table('parties')
