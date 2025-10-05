"""repair_questionnaire_migration_idempotent

Migration de réparation IDEMPOTENTE pour la conformité RGPD.
Cette migration peut être exécutée plusieurs fois sans erreur.

Revision ID: d075495fa046
Revises: f0c339eccfe7
Create Date: 2025-10-05 11:21:06.173689

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision: str = 'd075495fa046'
down_revision: Union[str, None] = 'f0c339eccfe7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Migration idempotente : vérifie l'existence avant de créer/supprimer
    """
    conn = op.get_bind()
    inspector = inspect(conn)
    
    # 1. Supprimer la table questionnaire_responses si elle existe encore
    existing_tables = inspector.get_table_names()
    if 'questionnaire_responses' in existing_tables:
        print("✓ Suppression de la table questionnaire_responses")
        op.drop_table('questionnaire_responses')
    else:
        print("✓ Table questionnaire_responses déjà supprimée")
    
    # 2. Ajouter la colonne questionnaire_validated si elle n'existe pas
    bookings_columns = [col['name'] for col in inspector.get_columns('bookings')]
    if 'questionnaire_validated' not in bookings_columns:
        print("✓ Ajout de la colonne questionnaire_validated")
        op.add_column('bookings', sa.Column('questionnaire_validated', sa.Boolean(), nullable=True))
    else:
        print("✓ Colonne questionnaire_validated déjà présente")
    
    print("✅ Migration de réparation terminée avec succès")


def downgrade() -> None:
    """
    Downgrade idempotent
    """
    conn = op.get_bind()
    inspector = inspect(conn)
    
    # Supprimer la colonne si elle existe
    bookings_columns = [col['name'] for col in inspector.get_columns('bookings')]
    if 'questionnaire_validated' in bookings_columns:
        op.drop_column('bookings', 'questionnaire_validated')
    
    # Recréer la table questionnaire_responses si elle n'existe pas
    existing_tables = inspector.get_table_names()
    if 'questionnaire_responses' not in existing_tables:
        op.create_table(
            'questionnaire_responses',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('booking_id', sa.Integer(), nullable=False),
            sa.Column('questionnaire_type', sa.String(), nullable=False),
            sa.Column('responses', sa.Text(), nullable=False),
            sa.Column('is_eligible', sa.Boolean(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['booking_id'], ['bookings.id']),
            sa.PrimaryKeyConstraint('id')
        )
