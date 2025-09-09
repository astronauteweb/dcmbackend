#!/usr/bin/env python3
"""
Script pour mettre à jour les buffers de tous les services existants
pour que chaque prestation dure 2 heures au total
"""

from app.core.database import SessionLocal
from app.models import Service

def update_service_buffers():
    """Met à jour les buffers de tous les services pour atteindre 2h total"""
    db = SessionLocal()
    
    try:
        # Récupérer tous les services
        services = db.query(Service).all()
        
        for service in services:
            # Calculer le buffer nécessaire pour atteindre 120 minutes (2h)
            target_total_minutes = 120
            buffer_needed = target_total_minutes - service.duration_minutes
            
            # Mettre tout le buffer avant (plus logique pour la préparation)
            service.buffer_before_minutes = buffer_needed
            service.buffer_after_minutes = 0
            
            print(f"Service '{service.name}': {service.duration_minutes}min + {buffer_needed}min buffer = 120min total")
        
        db.commit()
        print(f"\n✅ Mise à jour terminée pour {len(services)} services")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Erreur lors de la mise à jour: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    update_service_buffers()
