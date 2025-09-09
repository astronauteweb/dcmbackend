#!/usr/bin/env python3
"""
Script pour mettre à jour les buffers des services existants en base de données.
Modifie pour utiliser buffer_after_minutes au lieu de buffer_before_minutes.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import sessionmaker
from app.core.database import engine, get_db
from app.models import Service

def update_service_buffers():
    """Met à jour les buffers de tous les services pour utiliser buffer_after_minutes."""
    
    # Créer une session
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Récupérer tous les services
        services = db.query(Service).all()
        
        print(f"Mise à jour des buffers pour {len(services)} services...")
        
        for service in services:
            # Calculer le buffer nécessaire pour atteindre 2h (120 minutes)
            total_duration_needed = 120  # 2 heures
            buffer_needed = total_duration_needed - service.duration_minutes
            
            # Mettre à jour les buffers
            old_before = service.buffer_before_minutes
            old_after = service.buffer_after_minutes
            
            service.buffer_before_minutes = 0
            service.buffer_after_minutes = buffer_needed
            
            print(f"Service '{service.name}' ({service.duration_minutes}min):")
            print(f"  Avant: buffer_before={old_before}min, buffer_after={old_after}min")
            print(f"  Après: buffer_before=0min, buffer_after={buffer_needed}min")
            print(f"  Total: {service.duration_minutes + buffer_needed}min")
            print()
        
        # Sauvegarder les changements
        db.commit()
        print("✅ Mise à jour des buffers terminée avec succès!")
        
    except Exception as e:
        print(f"❌ Erreur lors de la mise à jour: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_service_buffers()
