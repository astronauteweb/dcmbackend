"""Add service categories

Revision ID: add_service_categories
Revises: 
Create Date: 2025-08-29 19:47:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_service_categories'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create service_categories table
    op.create_table('service_categories',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('slug', sa.String(), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=True),
    sa.Column('display_order', sa.Integer(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name'),
    sa.UniqueConstraint('slug')
    )
    op.create_index(op.f('ix_service_categories_id'), 'service_categories', ['id'], unique=False)
    
    # Add category_id to services table
    op.add_column('services', sa.Column('category_id', sa.Integer(), nullable=True))
    op.add_column('services', sa.Column('price', sa.Integer(), nullable=True))
    op.add_column('services', sa.Column('service_type', sa.String(), nullable=True))
    op.add_column('services', sa.Column('sessions_count', sa.Integer(), nullable=True))
    
    # Insert default categories
    categories_table = sa.table('service_categories',
        sa.column('name', sa.String),
        sa.column('slug', sa.String),
        sa.column('description', sa.Text),
        sa.column('is_active', sa.Boolean),
        sa.column('display_order', sa.Integer)
    )
    
    op.bulk_insert(categories_table, [
        {'name': 'Massage Prénatal', 'slug': 'prenatal', 'description': 'Massages adaptés aux futures mamans', 'is_active': True, 'display_order': 1},
        {'name': 'Massage Postnatal', 'slug': 'postnatal', 'description': 'Massages pour la récupération post-accouchement', 'is_active': True, 'display_order': 2},
        {'name': 'Massage Bébé', 'slug': 'bebe', 'description': 'Massages et ateliers pour les bébés', 'is_active': True, 'display_order': 3},
        {'name': 'Spa Bébé', 'slug': 'spa', 'description': 'Séances de spa relaxantes pour bébé', 'is_active': True, 'display_order': 4},
        {'name': 'Packs & Formules', 'slug': 'pack', 'description': 'Combinaisons de services à prix avantageux', 'is_active': True, 'display_order': 5}
    ])
    
    # Set default category for existing services (if any)
    op.execute("UPDATE services SET category_id = 1, sessions_count = 1 WHERE category_id IS NULL")
    
    # Make category_id not nullable
    op.alter_column('services', 'category_id', nullable=False)
    op.alter_column('services', 'sessions_count', nullable=False, server_default='1')
    
    # Create foreign key constraint
    op.create_foreign_key(None, 'services', 'service_categories', ['category_id'], ['id'])


def downgrade() -> None:
    op.drop_constraint(None, 'services', type_='foreignkey')
    op.drop_column('services', 'sessions_count')
    op.drop_column('services', 'service_type')
    op.drop_column('services', 'price')
    op.drop_column('services', 'category_id')
    op.drop_index(op.f('ix_service_categories_id'), table_name='service_categories')
    op.drop_table('service_categories')
