"""Ensure gift_vouchers.service_id exists with FK

Revision ID: a1f0f4fadd_service_id_fix
Revises: 0587d2cb1b9f
Create Date: 2025-09-22 15:17:50.987000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


def _has_constraint(bind, table_name, constraint_name):
    inspector = sa.inspect(bind)
    constraints = inspector.get_foreign_keys(table_name)
    return any(c['name'] == constraint_name for c in constraints)

def _has_column(bind, table_name, column_name):
    inspector = sa.inspect(bind)
    columns = [col['name'] for col in inspector.get_columns(table_name)]
    return column_name in columns

# revision identifiers, used by Alembic.
revision: str = 'a1f0f4fadd_service_id_fix'
down_revision: Union[str, None] = '0587d2cb1b9f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Vérifier si la colonne service_id existe déjà
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [col['name'] for col in inspector.get_columns('gift_vouchers')]
    
    if 'service_id' not in columns:
        # Utiliser le mode batch pour SQLite
        with op.batch_alter_table('gift_vouchers') as batch_op:
            # Ajouter la colonne service_id si elle n'existe pas
            batch_op.add_column(sa.Column('service_id', sa.Integer(), nullable=True))
            
            # Créer la clé étrangère
            batch_op.create_foreign_key(
                'fk_gift_vouchers_service_id',
                'services',
                ['service_id'], 
                ['id'],
                ondelete='SET NULL'
            )


def downgrade() -> None:
    bind = op.get_bind()

    # Supprimer la contrainte de clé étrangère si elle existe
    if _has_constraint(bind, "gift_vouchers", "fk_gift_vouchers_service_id"):
        with op.batch_alter_table('gift_vouchers') as batch_op:
            batch_op.drop_constraint("fk_gift_vouchers_service_id", type_="foreignkey")

    # Supprimer la colonne si elle existe
    if _has_column(bind, "gift_vouchers", "service_id"):
        with op.batch_alter_table('gift_vouchers') as batch_op:
            batch_op.drop_column("service_id")
