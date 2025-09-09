#!/usr/bin/env python3
"""
Script pour ajouter des disponibilités pour les 11 et 12 septembre 2025
"""

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Practitioner, Availability, AvailabilityType

def add_availability_sept_11_12():
    """Ajouter des disponibilités pour Marie et Sophie les 11 et 12 septembre"""
    db = SessionLocal()
    
    try:
        # Récupérer les praticiens
        marie = db.query(Practitioner).filter_by(name="Marie Dubois").first()
        sophie = db.query(Practitioner).filter_by(name="Sophie Martin").first()
        
        if not marie or not sophie:
            print("❌ Praticiens non trouvés")
            return
        
        # Dates cibles : 11 et 12 septembre 2025
        target_dates = [
            datetime(2025, 9, 11),  # Jeudi 11 septembre
            datetime(2025, 9, 12)   # Vendredi 12 septembre
        ]
        
        availabilities_added = 0
        
        for practitioner in [marie, sophie]:
            for target_date in target_dates:
                # Vérifier si des disponibilités existent déjà pour cette date
                existing = db.query(Availability).filter(
                    Availability.practitioner_id == practitioner.id,
                    Availability.start_datetime >= target_date.replace(hour=0, minute=0),
                    Availability.start_datetime < target_date.replace(hour=23, minute=59)
                ).first()
                
                if existing:
                    print(f"⚠️  Disponibilités déjà existantes pour {practitioner.name} le {target_date.strftime('%d/%m/%Y')}")
                    continue
                
                # Matin 9h-13h
                morning_availability = Availability(
                    practitioner_id=practitioner.id,
                    start_datetime=target_date.replace(hour=9, minute=0, second=0, microsecond=0),
                    end_datetime=target_date.replace(hour=13, minute=0, second=0, microsecond=0),
                    type=AvailabilityType.OPEN,
                    is_recurring=False
                )
                db.add(morning_availability)
                availabilities_added += 1
                
                # Après-midi 14h-18h
                afternoon_availability = Availability(
                    practitioner_id=practitioner.id,
                    start_datetime=target_date.replace(hour=14, minute=0, second=0, microsecond=0),
                    end_datetime=target_date.replace(hour=18, minute=0, second=0, microsecond=0),
                    type=AvailabilityType.OPEN,
                    is_recurring=False
                )
                db.add(afternoon_availability)
                availabilities_added += 1
                
                print(f"✅ Ajouté disponibilités pour {practitioner.name} le {target_date.strftime('%d/%m/%Y')} (9h-13h et 14h-18h)")
        
        db.commit()
        print(f"🎉 {availabilities_added} disponibilités ajoutées avec succès!")
        
        # Afficher un résumé
        print("\n📅 Résumé des disponibilités ajoutées:")
        for practitioner in [marie, sophie]:
            for target_date in target_dates:
                day_name = target_date.strftime('%A')
                day_name_fr = {
                    'Monday': 'Lundi', 'Tuesday': 'Mardi', 'Wednesday': 'Mercredi',
                    'Thursday': 'Jeudi', 'Friday': 'Vendredi', 'Saturday': 'Samedi', 'Sunday': 'Dimanche'
                }.get(day_name, day_name)
                
                print(f"  - {practitioner.name}: {day_name_fr} {target_date.strftime('%d/%m/%Y')} (9h-13h et 14h-18h)")
        
    except Exception as e:
        print(f"❌ Erreur lors de l'ajout des disponibilités: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("🔄 Ajout des disponibilités pour les 11 et 12 septembre...")
    add_availability_sept_11_12()
