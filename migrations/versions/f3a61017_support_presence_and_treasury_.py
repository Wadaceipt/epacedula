"""support presence and treasury reconciliation

Revision ID: f3a61017
Revises: e2a71007
Create Date: 2026-10-17 20:55:41.247289

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f3a61017'
down_revision = 'e2a71007'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('presence_sessions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('session_key', sa.String(length=64), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_presence_sessions_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_presence_sessions')),
    sa.UniqueConstraint('session_key', name=op.f('uq_presence_sessions_session_key'))
    )
    with op.batch_alter_table('presence_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_presence_sessions_last_seen_at'), ['last_seen_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_presence_sessions_user_id'), ['user_id'], unique=False)

    op.create_table('support_conversations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_support_conversations_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_support_conversations')),
    sa.UniqueConstraint('user_id', name=op.f('uq_support_conversations_user_id'))
    )
    op.create_table('support_messages',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('conversation_id', sa.Integer(), nullable=False),
    sa.Column('sender_id', sa.Integer(), nullable=False),
    sa.Column('from_admin', sa.Boolean(), nullable=False),
    sa.Column('body', sa.String(length=2000), nullable=False),
    sa.Column('client_token', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['conversation_id'], ['support_conversations.id'], name=op.f('fk_support_messages_conversation_id_support_conversations'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['sender_id'], ['users.id'], name=op.f('fk_support_messages_sender_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_support_messages')),
    sa.UniqueConstraint('sender_id', 'client_token', name='uq_support_message_retry')
    )
    with op.batch_alter_table('support_messages', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_support_messages_conversation_id'), ['conversation_id'], unique=False)

    op.create_table('payment_allocations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('payment_id', sa.Integer(), nullable=False),
    sa.Column('collecting_office_id', sa.Integer(), nullable=False),
    sa.Column('collecting_barangay', sa.String(length=120), nullable=True),
    sa.Column('tax_amount', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('national_amount', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('barangay_amount', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('municipal_amount', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('cost_reference', sa.String(length=160), nullable=True),
    sa.Column('recorded_by_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('round(tax_amount * 100) = round(national_amount * 100) + round(barangay_amount * 100) + round(municipal_amount * 100)', name=op.f('ck_payment_allocations_allocation_balanced')),
    sa.CheckConstraint('tax_amount > 0 AND national_amount >= 0 AND barangay_amount >= 0 AND municipal_amount >= 0', name=op.f('ck_payment_allocations_allocation_amounts_positive')),
    sa.ForeignKeyConstraint(['collecting_office_id'], ['municipal_offices.id'], name=op.f('fk_payment_allocations_collecting_office_id_municipal_offices'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['payment_id'], ['payments.id'], name=op.f('fk_payment_allocations_payment_id_payments'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['recorded_by_id'], ['users.id'], name=op.f('fk_payment_allocations_recorded_by_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_payment_allocations')),
    sa.UniqueConstraint('payment_id', name=op.f('uq_payment_allocations_payment_id'))
    )
    op.create_table('remittance_receipts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('allocation_id', sa.Integer(), nullable=False),
    sa.Column('recipient', sa.String(length=20), nullable=False),
    sa.Column('amount', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('reference', sa.String(length=160), nullable=False),
    sa.Column('received_on', sa.Date(), nullable=False),
    sa.Column('received_by', sa.String(length=120), nullable=False),
    sa.Column('recorded_by_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('voided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('void_reason', sa.String(length=500), nullable=True),
    sa.Column('voided_by_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("recipient IN ('BARANGAY', 'MUNICIPAL', 'NATIONAL')", name=op.f('ck_remittance_receipts_remittance_recipient')),
    sa.CheckConstraint('amount > 0', name=op.f('ck_remittance_receipts_remittance_positive')),
    sa.ForeignKeyConstraint(['allocation_id'], ['payment_allocations.id'], name=op.f('fk_remittance_receipts_allocation_id_payment_allocations'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['recorded_by_id'], ['users.id'], name=op.f('fk_remittance_receipts_recorded_by_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['voided_by_id'], ['users.id'], name=op.f('fk_remittance_receipts_voided_by_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_remittance_receipts')),
    sa.UniqueConstraint('allocation_id', 'recipient', 'reference', name='uq_remittance_reference')
    )
    with op.batch_alter_table('remittance_receipts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_remittance_receipts_allocation_id'), ['allocation_id'], unique=False)



def downgrade():
    with op.batch_alter_table('remittance_receipts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_remittance_receipts_allocation_id'))

    op.drop_table('remittance_receipts')
    op.drop_table('payment_allocations')
    with op.batch_alter_table('support_messages', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_support_messages_conversation_id'))

    op.drop_table('support_messages')
    op.drop_table('support_conversations')
    with op.batch_alter_table('presence_sessions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_presence_sessions_user_id'))
        batch_op.drop_index(batch_op.f('ix_presence_sessions_last_seen_at'))

    op.drop_table('presence_sessions')
