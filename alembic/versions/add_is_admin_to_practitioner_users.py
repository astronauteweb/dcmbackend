"""
Add is_admin flag to practitioner_users

Revision ID: b7a1c2d3e4f5
Revises: ae6f86c3b697_merge_heads_after_integrating_
Create Date: 2025-09-16 17:27:00
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'b7a1c2d3e4f5'
down_revision = 'ae6f86c3b697'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Add column with a server default False to satisfy NOT NULL constraint for existing rows
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_cols = [col['name'] for col in inspector.get_columns('practitioner_users')]
    if 'is_admin' not in existing_cols:
        op.add_column(
            'practitioner_users',
            sa.Column('is_admin', sa.Boolean(), nullable=False, server_default=sa.false())
        )
    # Note: SQLite does not support dropping a column default with ALTER COLUMN.
    # We keep the server_default as-is, which is acceptable for SQLite.


def downgrade() -> None:
    op.drop_column('practitioner_users', 'is_admin')
