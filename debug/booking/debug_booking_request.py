#!/usr/bin/env python3
"""
Debug avec logging détaillé pour capturer exactement ce qui se passe lors d'une requête booking
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Service, Practitioner
from app.booking_service import BookingService
from app.availability_service import AvailabilityService

def debug_booking_request():
    db = SessionLocal()
    
    try:
        print("=== DEBUG REQUÊTE BOOKING DÉTAILLÉE ===\n")
        
        # Simuler exactement ce que fait le frontend
        # Le frontend sélectionne probablement un créneau affiché comme disponible
        
        # Test avec mardi (jour ouvrable confirmé)
        iso_time = "2025-09-02T09:30:00.000Z"  # Mardi 11h30 heure locale
        service_id = 1
        
        print(f"ISO time reçu: {iso_time}")
        
        # Parser comme le backend
        start_time = datetime.fromisoformat(iso_time.replace('Z', '+00:00'))
        if start_time.tzinfo is not None:
            start_time = start_time.replace(tzinfo=None)
        
        print(f"Datetime parsé: {start_time}")
        print(f"Date: {start_time.date()}")
        print(f"Weekday: {start_time.weekday()} (0=lundi)")
        print(f"Heure: {start_time.strftime('%H:%M')}")
        
        # Récupérer le service
        service = db.query(Service).filter(Service.id == service_id).first()
        end_time = start_time + timedelta(minutes=service.duration_minutes)
        
        print(f"\nService: {service.name}")
        print(f"Durée: {service.duration_minutes} minutes")
        print(f"Créneau demandé: {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")
        
        # Vérifier les disponibilités pour chaque praticien
        availability_service = AvailabilityService(db)
        
        for practitioner_id in [1, 2]:
            practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
            print(f"\n--- Praticien {practitioner_id}: {practitioner.name} ---")
            
            effective_availabilities = availability_service.get_effective_availability_for_date(
                practitioner_id, start_time.date()
            )
            
            print(f"Disponibilités effectives: {len(effective_availabilities)}")
            
            slot_covered = False
            for avail in effective_availabilities:
                print(f"  - {avail.start_datetime.strftime('%H:%M')} - {avail.end_datetime.strftime('%H:%M')}")
                
                # Vérification précise de couverture
                if (avail.start_datetime <= start_time and avail.end_datetime >= end_time):
                    print(f"    ✅ Couvre le créneau {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}")
                    slot_covered = True
                else:
                    print(f"    ❌ Ne couvre pas le créneau")
                    print(f"       Avail start: {avail.start_datetime}")
                    print(f"       Requested start: {start_time}")
                    print(f"       Avail end: {avail.end_datetime}")
                    print(f"       Requested end: {end_time}")
            
            if not slot_covered:
                print(f"  ⚠️  Aucune disponibilité ne couvre le créneau demandé")
            
            # Test direct de disponibilité
            booking_service = BookingService(db)
            is_available = booking_service._is_practitioner_available(
                practitioner_id, start_time, end_time
            )
            print(f"  Test _is_practitioner_available: {'✅ OUI' if is_available else '❌ NON'}")
        
        # Test assignation finale
        print(f"\n=== TEST ASSIGNATION ===")
        booking_service = BookingService(db)
        assigned = booking_service.assign_practitioners_for_booking(
            service_id, start_time, end_time
        )
        
        if assigned:
            print(f"✅ Assignation réussie: {assigned}")
        else:
            print(f"❌ Assignation échouée")
            
            # Debug supplémentaire
            print("\nDébug assignation:")
            practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
            print(f"Praticiens actifs: {len(practitioners)}")
            
            buffer_start = start_time - timedelta(minutes=service.buffer_before_minutes)
            buffer_end = end_time + timedelta(minutes=service.buffer_after_minutes)
            print(f"Avec buffers: {buffer_start.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')}")
            
            for p in practitioners:
                available = booking_service._is_practitioner_available(p.id, buffer_start, buffer_end)
                print(f"  {p.name}: {'✅' if available else '❌'}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    debug_booking_request()
