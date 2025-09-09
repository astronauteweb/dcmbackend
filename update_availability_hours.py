#!/usr/bin/env python3
"""
Script pour mettre à jour les heures d'ouverture jusqu'à 18h
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import sessionmaker
from app.core.database import engine
from app.models import Availability, AvailabilityType
from datetime import datetime, time

def update_availability_hours():
    """Met à jour les disponibilités pour aller jusqu'à 18h au lieu de 17h."""
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Récupérer toutes les disponibilités de l'après-midi qui finissent à 17h
        afternoon_availabilities = db.query(Availability).filter(
            Availability.type == AvailabilityType.OPEN,
            Availability.start_datetime.cast(time) == time(14, 0),  # Commence à 14h
            Availability.end_datetime.cast(time) == time(17, 0)     # Finit à 17h
        ).all()
        
        print(f"Mise à jour de {len(afternoon_availabilities)} disponibilités...")
        
        for availability in afternoon_availabilities:
            old_end = availability.end_datetime
            # Étendre jusqu'à 18h
            availability.end_datetime = availability.end_datetime.replace(hour=18)
            
            print(f"Praticien {availability.practitioner_id}: {old_end} -> {availability.end_datetime}")
        
        # Sauvegarder les changements
        db.commit()
        print("✅ Heures d'ouverture mises à jour jusqu'à 18h!")
        
    except Exception as e:
        print(f"❌ Erreur lors de la mise à jour: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_availability_hours()
