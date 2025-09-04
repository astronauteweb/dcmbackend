"""Add gift vouchers system

Revision ID: add_gift_vouchers
Revises: add_startup_period_config
Create Date: 2025-09-04 13:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_gift_vouchers'
down_revision = 'add_startup_period_config'
branch_labels = None
depends_on = None


def upgrade():
    # Create gift_vouchers table
    op.create_table('gift_vouchers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('voucher_number', sa.String(), nullable=False),
        sa.Column('amount_cents', sa.Integer(), nullable=False),
        sa.Column('status', sa.Enum('VALID', 'USED', 'EXPIRED', name='giftvoucherstatus'), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.Date(), nullable=False),
        sa.Column('used_at', sa.DateTime(), nullable=True),
        sa.Column('purchaser_name', sa.String(), nullable=False),
        sa.Column('purchaser_email', sa.String(), nullable=False),
        sa.Column('purchaser_phone', sa.String(), nullable=True),
        sa.Column('recipient_name', sa.String(), nullable=True),
        sa.Column('recipient_email', sa.String(), nullable=True),
        sa.Column('personal_message', sa.Text(), nullable=True),
        sa.Column('stripe_payment_intent_id', sa.String(), nullable=True),
        sa.Column('payment_status', sa.String(), nullable=False),
        sa.Column('booking_id', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['booking_id'], ['bookings.id'], ),
        sa.UniqueConstraint('voucher_number')
    )
    op.create_index(op.f('ix_gift_vouchers_id'), 'gift_vouchers', ['id'], unique=False)
    op.create_index(op.f('ix_gift_vouchers_voucher_number'), 'gift_vouchers', ['voucher_number'], unique=True)
    
    # Add gift voucher fields to bookings table
    op.add_column('bookings', sa.Column('gift_voucher_id', sa.Integer(), nullable=True))
    op.add_column('bookings', sa.Column('stripe_payment_intent_id', sa.String(), nullable=True))
    op.add_column('bookings', sa.Column('payment_status', sa.String(), nullable=False, server_default='pending'))
    op.add_column('bookings', sa.Column('amount_paid_cents', sa.Integer(), nullable=True))
    
    # Create foreign key constraint for gift_voucher_id
    op.create_foreign_key('fk_bookings_gift_voucher_id', 'bookings', 'gift_vouchers', ['gift_voucher_id'], ['id'])


def downgrade():
    # Drop foreign key constraint and columns from bookings
    op.drop_constraint('fk_bookings_gift_voucher_id', 'bookings', type_='foreignkey')
    op.drop_column('bookings', 'amount_paid_cents')
    op.drop_column('bookings', 'payment_status')
    op.drop_column('bookings', 'stripe_payment_intent_id')
    op.drop_column('bookings', 'gift_voucher_id')
    
    # Drop gift_vouchers table
    op.drop_index(op.f('ix_gift_vouchers_voucher_number'), table_name='gift_vouchers')
    op.drop_index(op.f('ix_gift_vouchers_id'), table_name='gift_vouchers')
    op.drop_table('gift_vouchers')
    
    # Drop enum type
    op.execute("DROP TYPE IF EXISTS giftvoucherstatus")
