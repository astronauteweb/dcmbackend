#!/usr/bin/env python3
"""
Script de debug pour diagnostiquer pourquoi aucun praticien n'est disponible
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Service, Practitioner, Availability, AvailabilityType
from app.booking_service import BookingService
from app.availability_service import AvailabilityService

def debug_practitioner_assignment():
    db = SessionLocal()
    
    try:
        print("=== DEBUG PRACTITIONER ASSIGNMENT ===\n")
        
        # 1. Vérifier les praticiens
        practitioners = db.query(Practitioner).all()
        print(f"Nombre de praticiens: {len(practitioners)}")
        for p in practitioners:
            print(f"  - {p.name} (ID: {p.id}, actif: {p.is_active})")
        
        if not practitioners:
            print("❌ PROBLÈME: Aucun praticien trouvé dans la base!")
            return
        
        # 2. Vérifier les services
        services = db.query(Service).filter(Service.is_active == True).all()
        print(f"\nNombre de services actifs: {len(services)}")
        for s in services:
            print(f"  - {s.name} (ID: {s.id}, durée: {s.duration_minutes}min, praticiens requis: {s.requires_practitioners})")
        
        if not services:
            print("❌ PROBLÈME: Aucun service actif trouvé!")
            return
        
        # 3. Tester avec le premier service
        service = services[0]
        print(f"\n=== TEST AVEC SERVICE: {service.name} ===")
        
        # Test pour demain à 10h
        test_datetime = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0) + timedelta(days=1)
        end_datetime = test_datetime + timedelta(minutes=service.duration_minutes)
        
        print(f"Créneau testé: {test_datetime.strftime('%Y-%m-%d %H:%M')} - {end_datetime.strftime('%H:%M')}")
        
        # 4. Vérifier les disponibilités pour chaque praticien
        availability_service = AvailabilityService(db)
        
        for practitioner in practitioners:
            print(f"\n--- Praticien: {practitioner.name} ---")
            
            # Vérifier les disponibilités effectives
            effective_availabilities = availability_service.get_effective_availability_for_date(
                practitioner.id, test_datetime.date()
            )
            
            print(f"Disponibilités effectives: {len(effective_availabilities)}")
            for avail in effective_availabilities:
                print(f"  - {avail.type.value}: {avail.start_datetime.strftime('%H:%M')} - {avail.end_datetime.strftime('%H:%M')}")
            
            # Vérifier si le praticien est disponible
            booking_service = BookingService(db)
            is_available = booking_service._is_practitioner_available(
                practitioner.id, test_datetime, end_datetime
            )
            print(f"Disponible pour le créneau: {'✅ OUI' if is_available else '❌ NON'}")
        
        # 5. Tester l'assignation
        print(f"\n=== TEST ASSIGNATION PRATICIENS ===")
        booking_service = BookingService(db)
        assigned = booking_service.assign_practitioners_for_booking(
            service.id, test_datetime, end_datetime
        )
        
        if assigned:
            print(f"✅ Praticiens assignés: {assigned}")
        else:
            print("❌ Aucun praticien assigné")
        
        # 6. Vérifier les disponibilités brutes
        print(f"\n=== DISPONIBILITÉS BRUTES ===")
        all_availabilities = db.query(Availability).all()
        print(f"Total disponibilités en base: {len(all_availabilities)}")
        
        for avail in all_availabilities[:5]:  # Afficher les 5 premières
            print(f"  - Praticien {avail.practitioner_id}: {avail.start_datetime} - {avail.end_datetime} ({avail.type.value})")
            if avail.recurrence_pattern:
                print(f"    Pattern: {avail.recurrence_pattern[:100]}...")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    debug_practitioner_assignment()
