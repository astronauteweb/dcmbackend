"""Add questionnaires system

Revision ID: add_questionnaires
Revises: add_gift_vouchers
Create Date: 2025-09-04 13:05:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_questionnaires'
down_revision = 'add_gift_vouchers'
branch_labels = None
depends_on = None


def upgrade():
    # Create questionnaire_responses table
    op.create_table('questionnaire_responses',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('booking_id', sa.Integer(), nullable=False),
        sa.Column('questionnaire_type', sa.Enum('PRENATAL_MASSAGE', 'SPA_BABY', 'WRAPPED_BATH', name='questionnairetype'), nullable=False),
        sa.Column('responses', sa.Text(), nullable=False),
        sa.Column('is_eligible', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['booking_id'], ['bookings.id'], )
    )
    op.create_index(op.f('ix_questionnaire_responses_id'), 'questionnaire_responses', ['id'], unique=False)
    op.create_index('ix_questionnaire_responses_booking_id', 'questionnaire_responses', ['booking_id'], unique=False)


def downgrade():
    # Drop questionnaire_responses table
    op.drop_index('ix_questionnaire_responses_booking_id', table_name='questionnaire_responses')
    op.drop_index(op.f('ix_questionnaire_responses_id'), table_name='questionnaire_responses')
    op.drop_table('questionnaire_responses')
    
    # Drop enum type
    op.execute("DROP TYPE IF EXISTS questionnairetype")
