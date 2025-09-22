"""adjust_services_to_2h_total_duration

Revision ID: 367fcdaab18c
Revises: a1f0f4fadd_service_id_fix
Create Date: 2025-09-22 21:57:45.662507

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision: str = '367fcdaab18c'
down_revision: Union[str, None] = 'a1f0f4fadd_service_id_fix'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Récupérer la connexion à la base de données
    conn = op.get_bind()
    session = Session(bind=conn)
    
    # Table des services
    services = table(
        'services',
        column('id', sa.Integer()),
        column('name', sa.String()),
        column('duration_minutes', sa.Integer()),
        column('buffer_before_minutes', sa.Integer()),
        column('buffer_after_minutes', sa.Integer())
    )
    
    # Récupérer tous les services
    stmt = sa.select(
        services.c.id,
        services.c.name,
        services.c.duration_minutes,
        services.c.buffer_before_minutes,
        services.c.buffer_after_minutes
    )
    results = conn.execute(stmt).fetchall()
    
    # Pour chaque service, calculer le nouveau buffer_after_minutes
    for service in results:
        service_id, name, duration, buffer_before, _ = service
        
        # Calculer le nouveau buffer_after pour atteindre 2h (120 minutes) au total
        # buffer_after = 120 - duration - buffer_before
        # Si le résultat est négatif, on met à 0
        new_buffer_after = max(0, 120 - duration - buffer_before)
        
        # Mettre à jour le service avec le nouveau buffer_after
        conn.execute(
            services.update()
            .where(services.c.id == service_id)
            .values(buffer_after_minutes=new_buffer_after)
        )
        
        print(f"Service '{name}' (ID: {service_id}) - Durée: {duration} min, "
              f"Buffer avant: {buffer_before} min, "
              f"Nouveau buffer après: {new_buffer_after} min")
    
    session.commit()


def downgrade() -> None:
    # Dans le cas d'un rollback, on ne peut pas restaurer les valeurs précédentes
    # car nous ne les avons pas enregistrées. On laisse cette fonction vide
    # car c'est une migration à sens unique.
    pass
