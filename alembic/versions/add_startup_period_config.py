"""Add startup period configuration table

Revision ID: add_startup_period_config
Revises: add_room_system
Create Date: 2025-09-04 12:47:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_startup_period_config'
down_revision = 'add_room_system'
branch_labels = None
depends_on = None


def upgrade():
    # Create startup_period_config table
    op.create_table('startup_period_config',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('target_duration_minutes', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_startup_period_config_id'), 'startup_period_config', ['id'], unique=False)
    
    # Insert default configuration (startup period active, 2h target)
    op.execute("""
        INSERT INTO startup_period_config (is_active, target_duration_minutes, created_at, updated_at) 
        VALUES (true, 120, NOW(), NOW())
    """)


def downgrade():
    # Drop startup_period_config table
    op.drop_index(op.f('ix_startup_period_config_id'), table_name='startup_period_config')
    op.drop_table('startup_period_config')
