#!/usr/bin/env python3
"""
Test pour vérifier que le fix de AvailabilityService fonctionne
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, date
from app.database import SessionLocal
from app.availability_service import AvailabilityService
from app.booking_service import BookingService

def test_fix_verification():
    db = SessionLocal()
    
    try:
        print("=== TEST APRÈS FIX ===\n")
        
        # Test avec lundi (jour ouvrable)
        test_date = date(2025, 9, 2)  # Mardi
        print(f"Test pour {test_date} (weekday: {test_date.weekday()})")
        
        availability_service = AvailabilityService(db)
        
        # Test praticien 1
        effective = availability_service.get_effective_availability_for_date(1, test_date)
        print(f"\nPraticien 1 - Disponibilités effectives: {len(effective)}")
        for eff in effective:
            print(f"  - {eff.start_datetime.strftime('%H:%M')} - {eff.end_datetime.strftime('%H:%M')}")
        
        # Test assignation booking
        if effective:
            test_datetime = datetime.combine(test_date, datetime.strptime("10:00", "%H:%M").time())
            end_datetime = test_datetime.replace(hour=11)  # 1h de service
            
            booking_service = BookingService(db)
            is_available = booking_service._is_practitioner_available(1, test_datetime, end_datetime)
            print(f"\nPraticien disponible pour 10h-11h: {'✅ OUI' if is_available else '❌ NON'}")
            
            assigned = booking_service.assign_practitioners_for_booking(1, test_datetime, end_datetime)
            print(f"Assignation réussie: {'✅ OUI' if assigned else '❌ NON'}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    test_fix_verification()
