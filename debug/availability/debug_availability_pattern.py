#!/usr/bin/env python3
"""
Debug du format des patterns de récurrence pour comprendre pourquoi get_effective_availability_for_date ne fonctionne pas
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import json
from datetime import datetime, date
from app.core.database import SessionLocal
from app.models import Availability, AvailabilityType
from app.availability_service import AvailabilityService

def debug_availability_patterns():
    db = SessionLocal()
    
    try:
        print("=== DEBUG PATTERNS DE RÉCURRENCE ===\n")
        
        # 1. Examiner les patterns existants
        availabilities = db.query(Availability).filter(
            Availability.is_recurring == True,
            Availability.recurrence_pattern.isnot(None)
        ).limit(3).all()
        
        print(f"Disponibilités récurrentes trouvées: {len(availabilities)}")
        
        for i, avail in enumerate(availabilities):
            print(f"\n--- Disponibilité {i+1} ---")
            print(f"Praticien ID: {avail.practitioner_id}")
            print(f"Start: {avail.start_datetime}")
            print(f"End: {avail.end_datetime}")
            print(f"Pattern brut: {avail.recurrence_pattern[:200]}...")
            
            try:
                pattern = json.loads(avail.recurrence_pattern)
                print(f"Pattern parsé:")
                for key, value in pattern.items():
                    print(f"  {key}: {value}")
            except Exception as e:
                print(f"❌ Erreur parsing JSON: {e}")
        
        # 2. Test avec une date spécifique
        test_date = date(2025, 8, 31)  # Samedi
        print(f"\n=== TEST POUR {test_date} (weekday: {test_date.weekday()}) ===")
        
        availability_service = AvailabilityService(db)
        
        for practitioner_id in [1, 2]:
            print(f"\n--- Praticien {practitioner_id} ---")
            effective = availability_service.get_effective_availability_for_date(
                practitioner_id, test_date
            )
            print(f"Disponibilités effectives: {len(effective)}")
            
            for eff in effective:
                print(f"  - {eff.start_datetime} - {eff.end_datetime}")
        
        # 3. Test avec lundi (jour ouvrable)
        test_date_monday = date(2025, 9, 1)  # Lundi
        print(f"\n=== TEST POUR {test_date_monday} (weekday: {test_date_monday.weekday()}) ===")
        
        for practitioner_id in [1, 2]:
            print(f"\n--- Praticien {practitioner_id} ---")
            effective = availability_service.get_effective_availability_for_date(
                practitioner_id, test_date_monday
            )
            print(f"Disponibilités effectives: {len(effective)}")
            
            for eff in effective:
                print(f"  - {eff.start_datetime} - {eff.end_datetime}")
        
        # 4. Analyser le format attendu vs réel
        print(f"\n=== ANALYSE FORMAT ===")
        if availabilities:
            pattern = json.loads(availabilities[0].recurrence_pattern)
            print(f"Format trouvé: {pattern.get('type', 'UNKNOWN')}")
            
            if pattern.get("type") == "weekly":
                print(f"Days of week: {pattern.get('days_of_week', [])}")
                print(f"Time slots: {pattern.get('time_slots', [])}")
                
                # Vérifier le format des time_slots
                time_slots = pattern.get('time_slots', [])
                if time_slots:
                    first_slot = time_slots[0]
                    print(f"Premier slot: {first_slot}")
                    print(f"Clés disponibles: {list(first_slot.keys())}")
    
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    debug_availability_patterns()
