#!/usr/bin/env python3
"""
Debug avec les données exactes de la requête qui échoue
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Service, Practitioner
from app.booking_service import BookingService
from app.availability_service import AvailabilityService

def debug_exact_request():
    db = SessionLocal()
    
    try:
        print("=== DEBUG REQUÊTE EXACTE ===\n")
        
        # D'après les logs, la requête échoue sur Reservation.tsx:84
        # Testons avec les données exactes du formulaire
        
        # Données du formulaire visible dans la capture
        service_id = 1  # Premier service (Massage prénatal)
        customer_name = "julien amet"
        customer_email = "julien.amet@gmail.com"
        customer_phone = "0777250830"
        notes = "test"
        
        # Le créneau sélectionné - testons plusieurs possibilités
        test_times = [
            "2025-08-30T15:00:00.000Z",  # Aujourd'hui 17h
            "2025-08-31T08:00:00.000Z",  # Demain 10h
            "2025-09-02T08:00:00.000Z",  # Lundi 10h
            "2025-09-02T12:00:00.000Z",  # Lundi 14h
        ]
        
        for iso_time in test_times:
            print(f"\n--- Test avec {iso_time} ---")
            
            # Parser exactement comme le backend
            start_time = datetime.fromisoformat(iso_time.replace('Z', '+00:00'))
            if start_time.tzinfo is not None:
                start_time = start_time.replace(tzinfo=None)
            
            print(f"Datetime parsé: {start_time}")
            print(f"Date: {start_time.date()}, Weekday: {start_time.weekday()}")
            
            # Récupérer le service
            service = db.query(Service).filter(Service.id == service_id).first()
            if not service:
                print("❌ Service non trouvé")
                continue
                
            end_time = start_time + timedelta(minutes=service.duration_minutes)
            print(f"Service: {service.name} ({service.duration_minutes}min)")
            print(f"Créneau: {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")
            
            # Vérifier disponibilités
            availability_service = AvailabilityService(db)
            effective_availabilities = availability_service.get_effective_availability_for_date(
                1, start_time.date()  # Praticien 1
            )
            
            print(f"Disponibilités effectives: {len(effective_availabilities)}")
            slot_covered = False
            for avail in effective_availabilities:
                covers = avail.start_datetime <= start_time and avail.end_datetime >= end_time
                print(f"  - {avail.start_datetime.strftime('%H:%M')} - {avail.end_datetime.strftime('%H:%M')} : {'✅' if covers else '❌'}")
                if covers:
                    slot_covered = True
            
            # Test assignation
            booking_service = BookingService(db)
            assigned = booking_service.assign_practitioners_for_booking(
                service_id, start_time, end_time
            )
            
            result = "✅ SUCCÈS" if assigned else "❌ ÉCHEC"
            print(f"Résultat: {result}")
            
            if not assigned:
                # Debug plus poussé
                practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
                print(f"Debug: {len(practitioners)} praticiens actifs")
                
                for p in practitioners:
                    is_available = booking_service._is_practitioner_available(p.id, start_time, end_time)
                    print(f"  {p.name}: {'✅' if is_available else '❌'}")
                    
                    if not is_available:
                        # Vérifier pourquoi pas disponible
                        effective = availability_service.get_effective_availability_for_date(p.id, start_time.date())
                        print(f"    Disponibilités: {len(effective)}")
                        for eff in effective:
                            covers = eff.start_datetime <= start_time and eff.end_datetime >= end_time
                            print(f"      {eff.start_datetime.strftime('%H:%M')}-{eff.end_datetime.strftime('%H:%M')}: {'OK' if covers else 'NON'}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    debug_exact_request()
