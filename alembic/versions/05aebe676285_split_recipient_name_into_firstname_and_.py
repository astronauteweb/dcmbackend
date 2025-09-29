"""split recipient_name into firstname and lastname

Revision ID: 05aebe676285
Revises: 9908c94ad5a7
Create Date: 2025-09-29 16:59:29.901075

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '05aebe676285'
down_revision: Union[str, None] = '9908c94ad5a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Ajouter les nouvelles colonnes seulement si elles n'existent pas
    connection = op.get_bind()
    
    # Vérifier si les colonnes existent déjà
    result = connection.execute(sa.text("PRAGMA table_info(gift_vouchers)"))
    columns = [row[1] for row in result.fetchall()]
    
    if 'recipient_firstname' not in columns:
        op.add_column('gift_vouchers', sa.Column('recipient_firstname', sa.String(), nullable=True))
    
    if 'recipient_lastname' not in columns:
        op.add_column('gift_vouchers', sa.Column('recipient_lastname', sa.String(), nullable=True))
    
    # Migrer les données existantes : diviser recipient_name en firstname/lastname
    # Si recipient_name contient un espace, diviser en prénom/nom
    # Sinon, mettre tout dans lastname
    connection = op.get_bind()
    connection.execute(sa.text("""
        UPDATE gift_vouchers 
        SET 
            recipient_firstname = CASE 
                WHEN recipient_name IS NOT NULL AND instr(recipient_name, ' ') > 0 
                THEN substr(recipient_name, 1, instr(recipient_name, ' ') - 1)
                ELSE NULL
            END,
            recipient_lastname = CASE 
                WHEN recipient_name IS NOT NULL AND instr(recipient_name, ' ') > 0 
                THEN substr(recipient_name, instr(recipient_name, ' ') + 1)
                WHEN recipient_name IS NOT NULL 
                THEN recipient_name
                ELSE NULL
            END
        WHERE recipient_name IS NOT NULL
    """))
    
    # Supprimer l'ancienne colonne
    op.drop_column('gift_vouchers', 'recipient_name')


def downgrade() -> None:
    # Recréer l'ancienne colonne
    op.add_column('gift_vouchers', sa.Column('recipient_name', sa.String(), nullable=True))
    
    # Migrer les données : concaténer firstname + lastname
    connection = op.get_bind()
    connection.execute(sa.text("""
        UPDATE gift_vouchers 
        SET recipient_name = CASE 
            WHEN recipient_firstname IS NOT NULL AND recipient_lastname IS NOT NULL 
            THEN recipient_firstname || ' ' || recipient_lastname
            WHEN recipient_lastname IS NOT NULL 
            THEN recipient_lastname
            WHEN recipient_firstname IS NOT NULL 
            THEN recipient_firstname
            ELSE NULL
        END
        WHERE recipient_firstname IS NOT NULL OR recipient_lastname IS NOT NULL
    """))
    
    # Supprimer les nouvelles colonnes
    op.drop_column('gift_vouchers', 'recipient_lastname')
    op.drop_column('gift_vouchers', 'recipient_firstname')
