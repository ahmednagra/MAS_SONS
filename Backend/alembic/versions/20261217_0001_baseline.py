"""Baseline: the schema as create_all built it before Alembic.

Databases that already have these tables are compared with this file, not rebuilt
(app/Utils/migrations.py). Do not edit it.

Revision ID: 0001
Revises: 
Create Date: 2026-12-17 07:57:16.230483+00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # users.email and the contact_email columns are CITEXT.
    op.execute("CREATE EXTENSION IF NOT EXISTS citext WITH SCHEMA public")
    op.create_table('magic_link_tokens',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('email', sa.Text(), nullable=False),
    sa.Column('token_hash', sa.Text(), nullable=False),
    sa.Column('purpose', sa.Text(), nullable=False),
    sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=False),
    sa.Column('consumed_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('ip_address', postgresql.INET(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("purpose IN ('login','verify_email')", name='ck_magic_link_tokens_purpose'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('token_hash')
    )
    op.create_index('idx_magic_link_tokens_email', 'magic_link_tokens', ['email'], unique=False, postgresql_where=sa.text('consumed_at IS NULL'))
    op.create_table('users',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('email', sa.Text(), nullable=False),
    sa.Column('email_verified_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('full_name', sa.Text(), nullable=False),
    sa.Column('phone', sa.Text(), nullable=True),
    sa.Column('user_type', sa.Text(), nullable=False),
    sa.Column('staff_role', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), server_default='active', nullable=False),
    sa.Column('timezone', sa.Text(), server_default='UTC', nullable=False),
    sa.Column('locale', sa.Text(), server_default='en', nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("staff_role IN ('admin','stock_manager','sales')", name='ck_users_staff_role'),
    sa.CheckConstraint("staff_role IS NULL OR user_type = 'staff'", name='chk_users_staff_role_requires_staff'),
    sa.CheckConstraint("status IN ('active','suspended','deleted')", name='ck_users_status'),
    sa.CheckConstraint("user_type IN ('buyer','staff')", name='ck_users_user_type'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_users_email', 'users', ['email'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_users_type_status', 'users', ['user_type', 'status'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_table('audit_logs',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('entity_type', sa.Text(), nullable=False),
    sa.Column('entity_id', sa.BigInteger(), nullable=False),
    sa.Column('action', sa.Text(), nullable=False),
    sa.Column('changed_fields', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('actor_type', sa.Text(), nullable=False),
    sa.Column('actor_user_id', sa.BigInteger(), nullable=True),
    sa.Column('ip_address', postgresql.INET(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("action IN ('create','update','delete')", name='ck_audit_logs_action'),
    sa.CheckConstraint("actor_type IN ('staff','system','buyer')", name='ck_audit_logs_actor_type'),
    sa.CheckConstraint("entity_type IN ('unit','quote_request','sourcing_request','buyback_lead','review','user','order')", name='ck_audit_logs_entity_type'),
    sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', 'created_at'),
    postgresql_partition_by='RANGE (created_at)'
    )
    op.create_index('idx_audit_logs_actor', 'audit_logs', ['actor_user_id', 'created_at'], unique=False, postgresql_where=sa.text('actor_user_id IS NOT NULL'))
    op.create_index('idx_audit_logs_entity', 'audit_logs', ['entity_type', 'entity_id', 'created_at'], unique=False)
    op.create_index('idx_audit_logs_fields_gin', 'audit_logs', ['changed_fields'], unique=False, postgresql_using='gin')
    op.create_table('auth_identities',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('provider_subject', sa.Text(), nullable=True),
    sa.Column('password_hash', sa.Text(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('last_used_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("(provider = 'password' AND password_hash IS NOT NULL) OR (provider != 'password' AND password_hash IS NULL)", name='chk_auth_identities_password_hash_only_for_password'),
    sa.CheckConstraint("provider IN ('password','google','magic_link')", name='ck_auth_identities_provider'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_auth_identities_google_subject', 'auth_identities', ['provider_subject'], unique=True, postgresql_where=sa.text("provider = 'google'"))
    op.create_index('uq_auth_identities_user_provider', 'auth_identities', ['user_id', 'provider'], unique=True)
    op.create_table('buyback_leads',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('phone', sa.Text(), nullable=False),
    sa.Column('vehicle_or_equipment_description', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), server_default='new', nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("status IN ('new','contacted','closed')", name='ck_buyback_leads_status'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_buyback_leads_status', 'buyback_leads', ['status', 'created_at'], unique=False)
    op.create_table('destinations',
    sa.Column('country_code', sa.Text(), nullable=False),
    sa.Column('country_name', sa.Text(), nullable=False),
    sa.Column('primary_port', sa.Text(), nullable=False),
    sa.Column('origin_port', sa.Text(), nullable=False),
    sa.Column('estimated_transit_days', sa.SmallInteger(), nullable=True),
    sa.Column('shipping_mode', sa.Text(), nullable=True),
    sa.Column('import_regulations_summary', sa.Text(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("origin_port IN ('Yokohama','Nagoya')", name='ck_destinations_origin_port'),
    sa.CheckConstraint("shipping_mode IN ('roro','container','both')", name='ck_destinations_shipping_mode'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('country_code')
    )
    op.create_table('email_logs',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('to_email', sa.Text(), nullable=False),
    sa.Column('template_name', sa.Text(), nullable=False),
    sa.Column('subject', sa.Text(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('provider_message_id', sa.Text(), nullable=True),
    sa.Column('error_code', sa.Text(), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('attempts', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('extra', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', 'created_at'),
    postgresql_partition_by='RANGE (created_at)'
    )
    op.create_index('idx_email_logs_extra_gin', 'email_logs', ['extra'], unique=False, postgresql_using='gin')
    op.create_index('idx_email_logs_status', 'email_logs', ['status'], unique=False, postgresql_where=sa.text("status IN ('queued', 'retrying')"))
    op.create_index('idx_email_logs_to_email', 'email_logs', ['to_email'], unique=False)
    op.create_index('idx_email_logs_user_created', 'email_logs', ['user_id', 'created_at'], unique=False)
    op.create_table('features',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('category', sa.Text(), nullable=False),
    sa.Column('applies_to', sa.Text(), server_default='both', nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("applies_to IN ('vehicle','equipment','both')", name='ck_features_applies_to'),
    sa.CheckConstraint("category IN ('comfort','safety','exterior','mechanical','equipment_attachment')", name='ck_features_category'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_features_category', 'features', ['category', 'applies_to'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('uq_features_name', 'features', ['name'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_table('notification_preferences',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('channel_preferences', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('is_email_paused', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('marketing_opt_in', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('quiet_hours_start', sa.Time(), nullable=True),
    sa.Column('quiet_hours_end', sa.Time(), nullable=True),
    sa.Column('timezone', sa.Text(), server_default='UTC', nullable=False),
    sa.Column('digest_frequency', sa.Text(), server_default='realtime', nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("digest_frequency IN ('realtime','daily','weekly','never')", name='ck_notification_preferences_digest_frequency'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id')
    )
    op.create_table('notifications',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('recipient_type', sa.Text(), nullable=False),
    sa.Column('recipient_id', sa.BigInteger(), nullable=False),
    sa.Column('notification_type', sa.Text(), nullable=False),
    sa.Column('category', sa.Text(), nullable=False),
    sa.Column('priority', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('action_url', sa.Text(), nullable=True),
    sa.Column('source_entity_type', sa.Text(), nullable=True),
    sa.Column('source_entity_id', sa.BigInteger(), nullable=True),
    sa.Column('status', sa.Text(), server_default='unread', nullable=False),
    sa.Column('read_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("priority IN ('low','normal','high','critical')", name='ck_notifications_priority'),
    sa.CheckConstraint("recipient_type IN ('user','staff')", name='ck_notifications_recipient_type'),
    sa.CheckConstraint("status IN ('unread','read','archived')", name='ck_notifications_status'),
    sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', 'created_at'),
    postgresql_partition_by='RANGE (created_at)'
    )
    op.create_index('idx_notifications_expires', 'notifications', ['expires_at'], unique=False, postgresql_where=sa.text('expires_at IS NOT NULL'))
    op.create_index('idx_notifications_recipient_status', 'notifications', ['recipient_id', 'status', 'created_at'], unique=False)
    op.create_table('refresh_tokens',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('token_hash', sa.Text(), nullable=False),
    sa.Column('family_id', sa.UUID(), nullable=False),
    sa.Column('replaced_by_id', sa.BigInteger(), nullable=True),
    sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=False),
    sa.Column('revoked_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('user_agent', sa.Text(), nullable=True),
    sa.Column('ip_address', postgresql.INET(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['replaced_by_id'], ['refresh_tokens.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('token_hash')
    )
    op.create_index('idx_refresh_tokens_family', 'refresh_tokens', ['family_id'], unique=False)
    op.create_index('idx_refresh_tokens_user', 'refresh_tokens', ['user_id'], unique=False, postgresql_where=sa.text('revoked_at IS NULL'))
    op.create_table('saved_searches',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.Text(), nullable=True),
    sa.Column('filters', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('alert_enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('last_notified_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_saved_searches_alerts', 'saved_searches', ['alert_enabled'], unique=False, postgresql_where=sa.text('alert_enabled IS true'))
    op.create_table('units',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('category', sa.Text(), nullable=False),
    sa.Column('body_type', sa.Text(), nullable=False),
    sa.Column('make', sa.Text(), nullable=False),
    sa.Column('model', sa.Text(), nullable=False),
    sa.Column('year', sa.SmallInteger(), nullable=False),
    sa.Column('color', sa.Text(), nullable=True),
    sa.Column('price_usd', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('port', sa.Text(), nullable=False),
    sa.Column('mileage_km', sa.Integer(), nullable=True),
    sa.Column('operating_hours', sa.Integer(), nullable=True),
    sa.Column('steering_position', sa.Text(), nullable=True),
    sa.Column('auction_grade', sa.Text(), nullable=False),
    sa.Column('repair_history', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('one_owner', sa.Boolean(), nullable=True),
    sa.Column('auction_sheet_url', sa.Text(), nullable=True),
    sa.Column('chassis_number', sa.Text(), nullable=False),
    sa.Column('engine', sa.Text(), nullable=True),
    sa.Column('displacement_cc', sa.Integer(), nullable=True),
    sa.Column('drivetrain', sa.Text(), nullable=True),
    sa.Column('fuel_type', sa.Text(), nullable=True),
    sa.Column('transmission', sa.Text(), nullable=True),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('search_vector', postgresql.TSVECTOR(), nullable=True),
    sa.Column('status', sa.Text(), server_default='in_stock', nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("auction_grade IN ('5','4.5','4','3.5','3','R','RA')", name='ck_units_auction_grade'),
    sa.CheckConstraint("category IN ('vehicle','equipment')", name='ck_units_category'),
    sa.CheckConstraint("status IN ('in_stock','sold','sourcing')", name='ck_units_status'),
    sa.CheckConstraint("steering_position IN ('LHD','RHD')", name='ck_units_steering_position'),
    sa.CheckConstraint('mileage_km IS NULL OR mileage_km >= 0', name='chk_units_mileage_nonneg'),
    sa.CheckConstraint('operating_hours IS NULL OR operating_hours >= 0', name='chk_units_hours_nonneg'),
    sa.CheckConstraint('price_usd > 0', name='chk_units_price_positive'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_units_grade', 'units', ['auction_grade'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_units_make_model', 'units', ['make', 'model'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_units_price', 'units', ['price_usd'], unique=False, postgresql_where=sa.text("deleted_at IS NULL AND status = 'in_stock'"))
    op.create_index('idx_units_search_vector', 'units', ['search_vector'], unique=False, postgresql_using='gin')
    op.create_index('idx_units_status_category', 'units', ['status', 'category'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('uq_units_slug', 'units', ['slug'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_table('websocket_connection_log',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('connection_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('role', sa.Text(), nullable=False),
    sa.Column('connected_at', sa.TIMESTAMP(timezone=True), nullable=False),
    sa.Column('disconnected_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('disconnect_reason', sa.Text(), nullable=True),
    sa.Column('ip_address', postgresql.INET(), nullable=True),
    sa.Column('instance_id', sa.Text(), nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("disconnect_reason IN ('client_close','idle_timeout','server_shutdown','error')", name='ck_websocket_connection_log_disconnect_reason'),
    sa.CheckConstraint("role IN ('buyer','staff')", name='ck_websocket_connection_log_role'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', 'created_at'),
    postgresql_partition_by='RANGE (created_at)'
    )
    op.create_index('idx_ws_log_open', 'websocket_connection_log', ['connection_id'], unique=False, postgresql_where=sa.text('disconnected_at IS NULL'))
    op.create_index('idx_ws_log_user', 'websocket_connection_log', ['user_id', 'connected_at'], unique=False)
    op.create_table('buyback_lead_photos',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('buyback_lead_id', sa.BigInteger(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('sort_order', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.ForeignKeyConstraint(['buyback_lead_id'], ['buyback_leads.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_buyback_lead_photos_lead', 'buyback_lead_photos', ['buyback_lead_id', 'sort_order'], unique=False)
    op.create_table('favorites',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_favorites_user', 'favorites', ['user_id', 'created_at'], unique=False)
    op.create_index('uq_favorites_user_unit', 'favorites', ['user_id', 'unit_id'], unique=True)
    op.create_table('quote_requests',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('contact_name', sa.Text(), nullable=False),
    sa.Column('contact_email', postgresql.CITEXT(), nullable=False),
    sa.Column('contact_whatsapp', sa.Text(), nullable=True),
    sa.Column('destination_country', sa.Text(), nullable=False),
    sa.Column('incoterm', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), server_default='pending', nullable=False),
    sa.Column('quoted_price_usd', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('quoted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("incoterm IN ('FOB','CFR','CIF')", name='ck_quote_requests_incoterm'),
    sa.CheckConstraint("status IN ('pending','quoted','closed')", name='ck_quote_requests_status'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['destination_country'], ['destinations.country_code'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_quote_requests_status', 'quote_requests', ['status', 'created_at'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_quote_requests_unit', 'quote_requests', ['unit_id'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_quote_requests_user', 'quote_requests', ['user_id'], unique=False, postgresql_where=sa.text('user_id IS NOT NULL AND deleted_at IS NULL'))
    op.create_table('sourcing_requests',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('contact_name', sa.Text(), nullable=False),
    sa.Column('contact_email', postgresql.CITEXT(), nullable=False),
    sa.Column('contact_whatsapp', sa.Text(), nullable=True),
    sa.Column('make', sa.Text(), nullable=True),
    sa.Column('model_description', sa.Text(), nullable=False),
    sa.Column('min_auction_grade', sa.Text(), nullable=True),
    sa.Column('budget_max_usd', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('destination_country', sa.Text(), nullable=True),
    sa.Column('quote_type', sa.Text(), nullable=True),
    sa.Column('buying_timeframe', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), server_default='pending', nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("min_auction_grade IN ('5','4.5','4','3.5','3','R','RA')", name='ck_sourcing_requests_min_auction_grade'),
    sa.CheckConstraint("quote_type IN ('FOB','CFR','CIF')", name='ck_sourcing_requests_quote_type'),
    sa.CheckConstraint("status IN ('pending','sourcing','found','closed')", name='ck_sourcing_requests_status'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['destination_country'], ['destinations.country_code'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_sourcing_requests_status', 'sourcing_requests', ['status', 'created_at'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_sourcing_requests_user', 'sourcing_requests', ['user_id'], unique=False, postgresql_where=sa.text('user_id IS NOT NULL AND deleted_at IS NULL'))
    op.create_table('unit_features',
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('feature_id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['feature_id'], ['features.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('unit_id', 'feature_id')
    )
    op.create_index('idx_unit_features_feature', 'unit_features', ['feature_id'], unique=False)
    op.create_table('unit_images',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('photo_type', sa.Text(), server_default='exterior', nullable=False),
    sa.Column('alt_text', sa.Text(), nullable=True),
    sa.Column('sort_order', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("photo_type IN ('exterior','interior','engine_bay','undercarriage','odometer','other')", name='ck_unit_images_photo_type'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_unit_images_unit', 'unit_images', ['unit_id', 'sort_order'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_table('orders',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('quote_request_id', sa.BigInteger(), nullable=True),
    sa.Column('sourcing_request_id', sa.BigInteger(), nullable=True),
    sa.Column('unit_id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('contact_name', sa.Text(), nullable=False),
    sa.Column('contact_email', postgresql.CITEXT(), nullable=False),
    sa.Column('final_price_usd', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('incoterm', sa.Text(), nullable=False),
    sa.Column('destination_country', sa.Text(), nullable=False),
    sa.Column('invoice_number', sa.Text(), nullable=True),
    sa.Column('payment_status', sa.Text(), server_default='pending_invoice', nullable=False),
    sa.Column('shipping_status', sa.Text(), server_default='pending', nullable=False),
    sa.Column('shipping_status_updated_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("incoterm IN ('FOB','CFR','CIF')", name='ck_orders_incoterm'),
    sa.CheckConstraint("payment_status IN ('pending_invoice','invoiced','paid')", name='ck_orders_payment_status'),
    sa.CheckConstraint("shipping_status IN ('pending','booked','loaded','departed','arrived','customs_clearance','delivered')", name='ck_orders_shipping_status'),
    sa.CheckConstraint('num_nonnulls(quote_request_id, sourcing_request_id) = 1', name='chk_orders_exactly_one_source'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['destination_country'], ['destinations.country_code'], ),
    sa.ForeignKeyConstraint(['quote_request_id'], ['quote_requests.id'], ),
    sa.ForeignKeyConstraint(['sourcing_request_id'], ['sourcing_requests.id'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_orders_status', 'orders', ['payment_status', 'shipping_status'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_orders_unit', 'orders', ['unit_id'], unique=False)
    op.create_index('idx_orders_user', 'orders', ['user_id'], unique=False, postgresql_where=sa.text('user_id IS NOT NULL AND deleted_at IS NULL'))
    op.create_index('uq_orders_invoice_number', 'orders', ['invoice_number'], unique=True, postgresql_where=sa.text('invoice_number IS NOT NULL'))
    op.create_index('uq_orders_quote_request', 'orders', ['quote_request_id'], unique=True, postgresql_where=sa.text('quote_request_id IS NOT NULL'))
    op.create_index('uq_orders_sourcing_request', 'orders', ['sourcing_request_id'], unique=True, postgresql_where=sa.text('sourcing_request_id IS NOT NULL'))
    op.create_table('reviews',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('quote_request_id', sa.BigInteger(), nullable=True),
    sa.Column('unit_id', sa.BigInteger(), nullable=True),
    sa.Column('reviewer_name', sa.Text(), nullable=False),
    sa.Column('destination_country', sa.Text(), nullable=True),
    sa.Column('rating', sa.SmallInteger(), nullable=True),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), server_default='pending', nullable=False),
    sa.Column('moderated_by_user_id', sa.BigInteger(), nullable=True),
    sa.Column('moderated_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("status IN ('pending','approved','rejected')", name='ck_reviews_status'),
    sa.CheckConstraint('rating IS NULL OR rating BETWEEN 1 AND 5', name='chk_reviews_rating_range'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['destination_country'], ['destinations.country_code'], ),
    sa.ForeignKeyConstraint(['moderated_by_user_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['quote_request_id'], ['quote_requests.id'], ),
    sa.ForeignKeyConstraint(['unit_id'], ['units.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_reviews_country', 'reviews', ['destination_country'], unique=False, postgresql_where=sa.text("status = 'approved'"))
    op.create_index('idx_reviews_status', 'reviews', ['status', 'created_at'], unique=False)
    op.create_table('order_fulfillment_details',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('order_id', sa.BigInteger(), nullable=False),
    sa.Column('consignee_name', sa.Text(), nullable=False),
    sa.Column('consignee_phone', sa.Text(), nullable=False),
    sa.Column('shipping_address_line1', sa.Text(), nullable=False),
    sa.Column('shipping_address_line2', sa.Text(), nullable=True),
    sa.Column('shipping_city', sa.Text(), nullable=False),
    sa.Column('shipping_state_province', sa.Text(), nullable=True),
    sa.Column('shipping_postal_code', sa.Text(), nullable=True),
    sa.Column('identity_document_type', sa.Text(), nullable=True),
    sa.Column('identity_document_url', sa.Text(), nullable=True),
    sa.Column('identity_verified_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('identity_verified_by', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("identity_document_type IN ('passport','national_id','driver_license')", name='ck_order_fulfillment_details_identity_document_type'),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['identity_verified_by'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_order_fulfillment_unverified', 'order_fulfillment_details', ['order_id'], unique=False, postgresql_where=sa.text('identity_verified_at IS NULL'))
    op.create_index('uq_order_fulfillment_order', 'order_fulfillment_details', ['order_id'], unique=True)
    op.create_table('review_photos',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('review_id', sa.BigInteger(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('sort_order', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['review_id'], ['reviews.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_review_photos_review', 'review_photos', ['review_id', 'sort_order'], unique=False)
    op.create_table('review_reports',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('review_id', sa.BigInteger(), nullable=False),
    sa.Column('reporter_email', postgresql.CITEXT(), nullable=True),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('resolved_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('deleted_by', sa.BigInteger(), nullable=True),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['review_id'], ['reviews.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_review_reports_unresolved', 'review_reports', ['review_id'], unique=False, postgresql_where=sa.text('resolved_at IS NULL'))


def downgrade() -> None:
    raise NotImplementedError("Undoing the baseline would drop every table. Drop the database instead.")
