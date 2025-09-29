"""fix recipient name split migration

Revision ID: bdfc1cbe1562
Revises: 05aebe676285
Create Date: 2025-09-29 17:25:01.973921

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bdfc1cbe1562'
down_revision: Union[str, None] = '05aebe676285'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Vérifier si la colonne recipient_name existe encore
    connection = op.get_bind()
    result = connection.execute(sa.text("PRAGMA table_info(gift_vouchers)"))
    columns = [row[1] for row in result.fetchall()]
    
    if 'recipient_name' in columns:
        # Migrer les données de recipient_name vers recipient_firstname/lastname si nécessaire
        result = connection.execute(sa.text("""
            SELECT COUNT(*) FROM gift_vouchers 
            WHERE recipient_name IS NOT NULL 
            AND (recipient_firstname IS NULL AND recipient_lastname IS NULL)
        """))
        
        count = result.scalar()
        if count > 0:
            # Migrer les données existantes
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
                AND (recipient_firstname IS NULL AND recipient_lastname IS NULL)
            """))
        
        # Supprimer l'ancienne colonne recipient_name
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
