#!/usr/bin/env python3
"""
Debug de la génération des créneaux pour comprendre pourquoi seulement 10h et 15h
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import get_db
from app.booking_service import BookingService
from app.models import Service, Practitioner

def debug_slot_generation_logic():
    """Debug de la logique de génération des créneaux"""
    
    db = next(get_db())
    
    # Test pour le 3 septembre 2025 (mardi)
    test_date = datetime(2025, 9, 3)
    start_of_day = test_date.replace(hour=8, minute=0, second=0, microsecond=0)
    end_of_day = test_date.replace(hour=18, minute=0, second=0, microsecond=0)
    
    print(f"=== DEBUG GÉNÉRATION CRÉNEAUX ===")
    print(f"Date: {test_date.strftime('%Y-%m-%d %A')}")
    print(f"Plage: {start_of_day.strftime('%H:%M')} - {end_of_day.strftime('%H:%M')}")
    
    # Récupérer le service
    service = db.query(Service).filter(Service.id == 1).first()
    print(f"\nService: {service.name}")
    print(f"Durée: {service.duration_minutes}min")
    print(f"Buffer avant: {service.buffer_before_minutes}min")
    print(f"Buffer après: {service.buffer_after_minutes}min")
    
    # Calculer la durée totale
    total_duration = service.duration_minutes + service.buffer_before_minutes + service.buffer_after_minutes
    print(f"Durée totale avec buffers: {total_duration}min")
    
    # Récupérer les praticiens
    practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
    print(f"Praticiens actifs: {len(practitioners)}")
    
    # Simuler la boucle de génération
    booking_service = BookingService(db)
    current_time = start_of_day
    slot_count = 0
    
    print(f"\n=== SIMULATION BOUCLE GÉNÉRATION ===")
    print(f"Intervalle: {booking_service.slot_interval_minutes}min")
    
    while current_time + timedelta(minutes=total_duration) <= end_of_day:
        slot_start = current_time
        slot_end = current_time + timedelta(minutes=service.duration_minutes)
        buffer_start = slot_start - timedelta(minutes=service.buffer_before_minutes)
        buffer_end = slot_end + timedelta(minutes=service.buffer_after_minutes)
        
        print(f"\nTest créneau {slot_start.strftime('%H:%M')}-{slot_end.strftime('%H:%M')}:")
        print(f"  Avec buffers: {buffer_start.strftime('%H:%M')}-{buffer_end.strftime('%H:%M')}")
        
        # Tester la disponibilité
        is_available = booking_service._is_slot_available_for_solo(buffer_start, buffer_end, practitioners)
        
        if is_available:
            print(f"  ✅ DISPONIBLE")
            slot_count += 1
        else:
            print(f"  ❌ Non disponible")
        
        current_time += timedelta(minutes=booking_service.slot_interval_minutes)
    
    print(f"\nCréneaux trouvés dans la simulation: {slot_count}")
    
    # Comparer avec la méthode réelle
    actual_slots = booking_service.get_available_slots(1, start_of_day, end_of_day)
    print(f"Créneaux retournés par get_available_slots: {len(actual_slots)}")
    
    if len(actual_slots) != slot_count:
        print("⚠️  DIFFÉRENCE DÉTECTÉE!")
    
    db.close()

if __name__ == "__main__":
    debug_slot_generation_logic()
