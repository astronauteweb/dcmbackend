#!/usr/bin/env python3
"""
Script pour débugger les slots de l'Atelier bain enveloppé
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import sessionmaker
from app.core.database import engine
from app.booking_service import BookingService
from app.models import Service, Practitioner, Availability
from datetime import datetime, timedelta

def debug_atelier_slots():
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Récupérer le service Atelier bain enveloppé
        atelier_service = db.query(Service).filter(Service.name == 'Atelier bain enveloppé').first()
        print(f"=== SERVICE ATELIER BAIN ENVELOPPÉ ===")
        print(f"ID: {atelier_service.id}")
        print(f"Durée: {atelier_service.duration_minutes}min")
        print(f"Buffer avant: {atelier_service.buffer_before_minutes}min")
        print(f"Buffer après: {atelier_service.buffer_after_minutes}min")
        print(f"Total: {atelier_service.duration_minutes + atelier_service.buffer_after_minutes}min")
        print(f"Room type requis: {atelier_service.room_type_required}")
        
        # Tester les slots pour le 9 septembre 2025
        booking_service = BookingService(db)
        test_date = datetime(2025, 9, 9)
        
        print(f"\n=== SLOTS DISPONIBLES POUR LE {test_date.date()} ===")
        end_date = test_date.replace(hour=23, minute=59, second=59)
        slots = booking_service.get_available_slots(atelier_service.id, test_date, end_date)
        
        if slots:
            for slot in slots:
                start_time = datetime.fromisoformat(slot['start_time'])
                end_time = datetime.fromisoformat(slot['end_time'])
                print(f"  {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")
        else:
            print("  Aucun slot disponible")
            
        # Vérifier les disponibilités des praticiens
        print(f"\n=== DISPONIBILITÉS PRATICIENS ===")
        practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
        for practitioner in practitioners:
            availabilities = db.query(Availability).filter(
                Availability.practitioner_id == practitioner.id,
                Availability.start_datetime <= test_date + timedelta(days=1),
                Availability.end_datetime >= test_date
            ).all()
            print(f"Praticien {practitioner.name}:")
            for avail in availabilities:
                print(f"  {avail.start_datetime} - {avail.end_datetime} ({avail.type})")
                
        # Test spécifique pour 11h et 16h
        print(f"\n=== TEST CRÉNEAUX SPÉCIFIQUES ===")
        test_slots = [
            datetime(2025, 9, 9, 11, 0),  # 11h
            datetime(2025, 9, 9, 16, 0),  # 16h
        ]
        
        for test_start in test_slots:
            test_end = test_start + timedelta(minutes=atelier_service.duration_minutes)
            buffer_start = test_start - timedelta(minutes=atelier_service.buffer_before_minutes)
            buffer_end = test_end + timedelta(minutes=atelier_service.buffer_after_minutes)
            
            print(f"\nTest créneau {test_start.strftime('%H:%M')}:")
            print(f"  Créneau principal: {test_start.strftime('%H:%M')} - {test_end.strftime('%H:%M')}")
            print(f"  Avec buffers: {buffer_start.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')}")
            
            # Vérifier si ce créneau serait dans la logique
            from app.services.room_service import RoomService
            room_service = RoomService(db)
            room_available = room_service.is_room_available_for_service(atelier_service, buffer_start, buffer_end)
            print(f"  Salle disponible: {room_available}")
            
            # Vérifier praticiens
            for practitioner in practitioners:
                if booking_service._is_practitioner_available_for_main_slot(practitioner.id, test_start, test_end):
                    if booking_service._has_no_booking_conflicts(practitioner.id, buffer_start, buffer_end):
                        print(f"  Praticien {practitioner.name}: DISPONIBLE")
                    else:
                        print(f"  Praticien {practitioner.name}: Conflit buffer")
                else:
                    print(f"  Praticien {practitioner.name}: Pas dans disponibilités")
                    
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    debug_atelier_slots()
