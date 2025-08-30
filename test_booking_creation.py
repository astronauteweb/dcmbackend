#!/usr/bin/env python3
"""
Test simple de création de booking pour diagnostiquer le problème
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models import Service, Practitioner, Availability, AvailabilityType
from app.booking_service import BookingService
from app.availability_service import AvailabilityService

def test_booking_creation():
    db = SessionLocal()
    
    try:
        print("=== TEST CRÉATION BOOKING ===\n")
        
        # 1. Vérifier praticiens
        practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
        print(f"Praticiens actifs: {len(practitioners)}")
        for p in practitioners:
            print(f"  - {p.name} (ID: {p.id})")
        
        # 2. Vérifier services
        services = db.query(Service).filter(Service.is_active == True).all()
        print(f"\nServices actifs: {len(services)}")
        for s in services:
            print(f"  - {s.name} (ID: {s.id}, durée: {s.duration_minutes}min)")
        
        if not practitioners or not services:
            print("❌ Manque praticiens ou services")
            return
        
        # 3. Test avec créneau simple
        service = services[0]
        test_time = datetime(2025, 8, 31, 10, 0)  # Demain 10h
        end_time = test_time + timedelta(minutes=service.duration_minutes)
        
        print(f"\n=== TEST CRÉNEAU ===")
        print(f"Service: {service.name}")
        print(f"Créneau: {test_time} - {end_time}")
        
        # 4. Vérifier disponibilités pour le premier praticien
        practitioner = practitioners[0]
        print(f"\nPraticien testé: {practitioner.name}")
        
        availability_service = AvailabilityService(db)
        effective_availabilities = availability_service.get_effective_availability_for_date(
            practitioner.id, test_time.date()
        )
        
        print(f"Disponibilités effectives: {len(effective_availabilities)}")
        for avail in effective_availabilities:
            print(f"  - {avail.type.value}: {avail.start_datetime} - {avail.end_datetime}")
            
            # Vérifier si le créneau est couvert
            if (avail.type == AvailabilityType.OPEN and 
                avail.start_datetime <= test_time and 
                avail.end_datetime >= end_time):
                print(f"    ✅ Couvre le créneau demandé")
            else:
                print(f"    ❌ Ne couvre pas le créneau")
        
        # 5. Test direct de disponibilité
        booking_service = BookingService(db)
        is_available = booking_service._is_practitioner_available(
            practitioner.id, test_time, end_time
        )
        print(f"\nPraticien disponible: {'✅ OUI' if is_available else '❌ NON'}")
        
        # 6. Test assignation
        assigned = booking_service.assign_practitioners_for_booking(
            service.id, test_time, end_time
        )
        print(f"Assignation: {assigned if assigned else '❌ ÉCHEC'}")
        
        # 7. Vérifier les disponibilités brutes
        print(f"\n=== DISPONIBILITÉS BRUTES ===")
        raw_availabilities = db.query(Availability).filter(
            Availability.practitioner_id == practitioner.id
        ).all()
        
        print(f"Disponibilités brutes pour {practitioner.name}: {len(raw_availabilities)}")
        for avail in raw_availabilities:
            print(f"  - {avail.start_datetime} - {avail.end_datetime} ({avail.type.value})")
            if avail.recurrence_pattern:
                print(f"    Récurrence: {avail.recurrence_pattern[:50]}...")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    test_booking_creation()
