#!/usr/bin/env python3
"""
Script pour mettre tous les buffers des services à 0
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import get_db
from app.models import Service

def set_all_buffers_to_zero():
    """Met tous les buffers des services à 0"""
    
    db = next(get_db())
    
    try:
        # Récupérer tous les services
        services = db.query(Service).all()
        
        print(f"=== MISE À JOUR DES BUFFERS ===")
        print(f"Services trouvés: {len(services)}")
        
        updated_count = 0
        
        for service in services:
            old_before = service.buffer_before_minutes
            old_after = service.buffer_after_minutes
            
            if old_before != 0 or old_after != 0:
                service.buffer_before_minutes = 0
                service.buffer_after_minutes = 0
                updated_count += 1
                
                print(f"Service {service.id} ({service.name}):")
                print(f"  Avant: {old_before}min avant, {old_after}min après")
                print(f"  Après: 0min avant, 0min après")
        
        if updated_count > 0:
            db.commit()
            print(f"\n✅ {updated_count} services mis à jour")
        else:
            print(f"\n✅ Tous les buffers étaient déjà à 0")
            
    except Exception as e:
        db.rollback()
        print(f"❌ Erreur: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    set_all_buffers_to_zero()
