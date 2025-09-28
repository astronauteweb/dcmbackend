"""Remove recurrence columns from availability table

Revision ID: remove_recurrence_cols
Revises: 
Create Date: 2024-09-28 14:40:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'remove_recurrence_cols'
down_revision = None  # Remplacer par la dernière révision existante
branch_labels = None
depends_on = None

def upgrade():
    """Remove is_recurring and recurrence_pattern columns from availabilities table"""
    # Supprimer les colonnes obsolètes
    op.drop_column('availabilities', 'is_recurring')
    op.drop_column('availabilities', 'recurrence_pattern')

def downgrade():
    """Re-add is_recurring and recurrence_pattern columns to availabilities table"""
    # Remettre les colonnes si besoin de rollback
    op.add_column('availabilities', sa.Column('is_recurring', sa.Boolean(), default=False))
    op.add_column('availabilities', sa.Column('recurrence_pattern', sa.String(), nullable=True))
