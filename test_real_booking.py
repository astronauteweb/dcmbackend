#!/usr/bin/env python3
"""
Test avec les données exactes du frontend pour reproduire l'erreur 409
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models import Service, Practitioner
from app.booking_service import BookingService
from app.availability_service import AvailabilityService

def test_real_booking():
    db = SessionLocal()
    
    try:
        print("=== TEST BOOKING RÉEL ===\n")
        
        # Simuler une requête du frontend
        # Le frontend envoie probablement une date/heure spécifique
        
        # Test avec différentes dates/heures
        test_cases = [
            ("2025-08-30T14:00:00.000Z", "Aujourd'hui 16h (UTC)"),
            ("2025-08-31T08:00:00.000Z", "Demain 10h (UTC)"),
            ("2025-09-02T08:00:00.000Z", "Mardi 10h (UTC)"),
            ("2025-09-02T13:00:00.000Z", "Mardi 15h (UTC)")
        ]
        
        service_id = 1  # Premier service
        
        for iso_time, description in test_cases:
            print(f"\n--- Test: {description} ---")
            print(f"ISO time: {iso_time}")
            
            # Parser comme le fait le backend
            start_time = datetime.fromisoformat(iso_time.replace('Z', '+00:00'))
            if start_time.tzinfo is not None:
                start_time = start_time.replace(tzinfo=None)
            
            print(f"Parsed time: {start_time}")
            print(f"Date: {start_time.date()}, Weekday: {start_time.weekday()}")
            
            # Récupérer le service
            service = db.query(Service).filter(Service.id == service_id).first()
            end_time = start_time + timedelta(minutes=service.duration_minutes)
            
            print(f"Service: {service.name} ({service.duration_minutes}min)")
            print(f"Créneau: {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")
            
            # Vérifier les disponibilités effectives
            availability_service = AvailabilityService(db)
            effective_availabilities = availability_service.get_effective_availability_for_date(
                1, start_time.date()  # Praticien 1
            )
            
            print(f"Disponibilités effectives: {len(effective_availabilities)}")
            for avail in effective_availabilities:
                print(f"  - {avail.start_datetime.strftime('%H:%M')} - {avail.end_datetime.strftime('%H:%M')}")
                
                # Vérifier si le créneau est couvert
                if (avail.start_datetime <= start_time and avail.end_datetime >= end_time):
                    print(f"    ✅ Couvre le créneau demandé")
                else:
                    print(f"    ❌ Ne couvre pas le créneau")
            
            # Test assignation
            booking_service = BookingService(db)
            assigned = booking_service.assign_practitioners_for_booking(
                service_id, start_time, end_time
            )
            
            result = "✅ SUCCÈS" if assigned else "❌ ÉCHEC"
            print(f"Résultat assignation: {result}")
            if assigned:
                print(f"Praticiens assignés: {assigned}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    test_real_booking()
