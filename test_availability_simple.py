#!/usr/bin/env python3
"""
Test simple pour identifier le problème de génération des disponibilités
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import json
from datetime import datetime, date
from app.database import get_db
from app.availability_service import AvailabilityService
from app.models import Availability, AvailabilityType

def test_availability_generation():
    """Test simple de génération des disponibilités"""
    
    db = next(get_db())
    
    print("=== TEST SIMPLE DISPONIBILITÉS ===")
    
    # 1. Vérifier les données en base
    availabilities = db.query(Availability).filter(Availability.is_recurring == True).all()
    print(f"Disponibilités récurrentes en base: {len(availabilities)}")
    
    for avail in availabilities:
        print(f"  Praticien {avail.practitioner_id}:")
        print(f"    Pattern: {avail.recurrence_pattern}")
        print(f"    Type: {avail.type}")
    
    # 2. Test manuel de la logique de génération
    target_date = date(2025, 9, 3)  # Mardi
    target_weekday = target_date.weekday()  # 1 (mardi)
    
    print(f"\nTest pour {target_date} (weekday: {target_weekday})")
    
    for avail in availabilities:
        if avail.recurrence_pattern:
            pattern = json.loads(avail.recurrence_pattern)
            print(f"\nPraticien {avail.practitioner_id} - Pattern:")
            print(f"  Type: {pattern.get('type')}")
            print(f"  Days of week: {pattern.get('days_of_week')}")
            print(f"  Time slots: {pattern.get('time_slots')}")
            
            # Test de la logique
            if pattern.get("type") == "weekly" and "days_of_week" in pattern:
                days_of_week_names = pattern.get("days_of_week", [])
                
                # Convertir les noms en numéros
                day_name_to_number = {
                    "monday": 0, "tuesday": 1, "wednesday": 2, 
                    "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6
                }
                days_of_week_numbers = [day_name_to_number.get(day.lower()) for day in days_of_week_names if day.lower() in day_name_to_number]
                
                print(f"  Jours convertis: {days_of_week_numbers}")
                print(f"  Target weekday {target_weekday} in {days_of_week_numbers}? {target_weekday in days_of_week_numbers}")
                
                if target_weekday in days_of_week_numbers:
                    time_slots = pattern.get("time_slots", [])
                    print(f"  ✅ Jour correspondant! Créneaux à générer: {len(time_slots)}")
                    
                    for slot in time_slots:
                        start_time_str = slot.get("start_time", "09:00")
                        end_time_str = slot.get("end_time", "17:00")
                        print(f"    {start_time_str} - {end_time_str}")
                else:
                    print(f"  ❌ Jour ne correspond pas")
    
    # 3. Test avec AvailabilityService
    print(f"\n=== TEST AVAILABILITY SERVICE ===")
    availability_service = AvailabilityService(db)
    
    for practitioner_id in [1, 2]:
        effective = availability_service.get_effective_availability_for_date(practitioner_id, target_date)
        print(f"Praticien {practitioner_id}: {len(effective)} disponibilités effectives")
        
        for avail in effective:
            print(f"  {avail.start_datetime.strftime('%H:%M')}-{avail.end_datetime.strftime('%H:%M')} ({avail.type})")
    
    db.close()

if __name__ == "__main__":
    test_availability_generation()
