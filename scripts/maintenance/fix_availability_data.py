#!/usr/bin/env python3
"""
Script pour corriger les données de disponibilité et permettre la génération de créneaux
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import json
from datetime import datetime, date
from app.core.database import get_db, engine
from app.models import Base, Availability, Practitioner, Service, AvailabilityType
from sqlalchemy.orm import Session

def create_tables():
    """Créer les tables si elles n'existent pas"""
    Base.metadata.create_all(bind=engine)
    print("✅ Tables créées/vérifiées")

def create_practitioners(db: Session):
    """Créer les praticiens de test"""
    # Supprimer les anciens praticiens
    db.query(Practitioner).delete()
    
    practitioners = [
        Practitioner(id=1, name="Marie Amet", email="marie@example.com", is_active=True),
        Practitioner(id=2, name="Morgane Darbon", email="morgane@example.com", is_active=True)
    ]
    
    for pract in practitioners:
        db.add(pract)
    
    db.commit()
    print("✅ Praticiens créés")

def create_services(db: Session):
    """Créer les services de test"""
    # Supprimer les anciens services
    db.query(Service).delete()
    
    services = [
        Service(
            id=1,
            name="Massage Relaxant",
            duration_minutes=60,
            buffer_before_minutes=15,
            buffer_after_minutes=15,
            requires_practitioners=1,
            is_active=True
        ),
        Service(
            id=2,
            name="Soin Duo",
            duration_minutes=90,
            buffer_before_minutes=15,
            buffer_after_minutes=15,
            requires_practitioners=2,
            is_active=True
        )
    ]
    
    for service in services:
        db.add(service)
    
    db.commit()
    print("✅ Services créés")

def create_recurring_availabilities(db: Session):
    """Créer les disponibilités récurrentes pour les praticiens"""
    # Supprimer les anciennes disponibilités
    db.query(Availability).delete()
    
    # Pattern de disponibilité : Lundi-Vendredi 9h-12h et 14h-17h
    pattern = {
        "type": "weekly",
        "days_of_week": ["monday", "tuesday", "wednesday", "thursday", "friday"],
        "time_slots": [
            {"start_time": "09:00", "end_time": "12:00"},
            {"start_time": "14:00", "end_time": "17:00"}
        ],
        "start_date": "2025-01-01",
        "end_date": "2025-12-31"
    }
    
    # Créer les disponibilités récurrentes pour chaque praticien
    for practitioner_id in [1, 2]:
        availability = Availability(
            practitioner_id=practitioner_id,
            start_datetime=datetime(2025, 1, 1, 9, 0),
            end_datetime=datetime(2025, 1, 1, 17, 0),
            type=AvailabilityType.OPEN,
            is_recurring=True,
            recurrence_pattern=json.dumps(pattern)
        )
        db.add(availability)
    
    db.commit()
    print("✅ Disponibilités récurrentes créées")

def test_availability_generation(db: Session):
    """Tester la génération des disponibilités effectives"""
    from app.availability_service import AvailabilityService
    
    availability_service = AvailabilityService(db)
    
    # Test pour le 3 septembre 2025 (mardi)
    test_date = date(2025, 9, 3)
    print(f"\n🧪 Test disponibilités effectives pour {test_date} (mardi):")
    
    for practitioner_id in [1, 2]:
        effective = availability_service.get_effective_availability_for_date(practitioner_id, test_date)
        print(f"  Praticien {practitioner_id}: {len(effective)} disponibilités")
        for avail in effective:
            print(f"    {avail.start_datetime.strftime('%H:%M')}-{avail.end_datetime.strftime('%H:%M')} ({avail.type})")

def test_slots_generation(db: Session):
    """Tester la génération des créneaux"""
    from app.booking_service import BookingService
    
    booking_service = BookingService(db)
    
    # Test pour le 3 septembre 2025
    test_date = datetime(2025, 9, 3)
    start_of_day = test_date.replace(hour=8, minute=0, second=0, microsecond=0)
    end_of_day = test_date.replace(hour=18, minute=0, second=0, microsecond=0)
    
    print(f"\n🧪 Test génération créneaux pour service 1:")
    print(f"  Date: {test_date.strftime('%Y-%m-%d %A')}")
    print(f"  Plage: {start_of_day.strftime('%H:%M')} - {end_of_day.strftime('%H:%M')}")
    
    slots = booking_service.get_available_slots(1, start_of_day, end_of_day)
    print(f"  Créneaux générés: {len(slots)}")
    
    if len(slots) > 0:
        print("  ✅ Premiers créneaux:")
        for slot in slots[:5]:
            start_time = datetime.fromisoformat(slot['start_time'])
            end_time = datetime.fromisoformat(slot['end_time'])
            print(f"    {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")
    else:
        print("  ❌ Aucun créneau généré")

def main():
    """Fonction principale"""
    print("🔧 Correction des données de disponibilité")
    print("=" * 50)
    
    # Créer les tables
    create_tables()
    
    # Obtenir une session de base de données
    db = next(get_db())
    
    try:
        # Créer les données de base
        create_practitioners(db)
        create_services(db)
        create_recurring_availabilities(db)
        
        # Tester la génération
        test_availability_generation(db)
        test_slots_generation(db)
        
        print("\n✅ Correction terminée avec succès!")
        print("Vous pouvez maintenant tester l'endpoint /api/slots")
        
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
