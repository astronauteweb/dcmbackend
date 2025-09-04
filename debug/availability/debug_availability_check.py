#!/usr/bin/env python3
"""
Debug simple pour vérifier la génération des créneaux
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import get_db
from app.booking_service import BookingService

def debug_simple():
    """Test simple de génération des créneaux"""
    
    db = next(get_db())
    booking_service = BookingService(db)
    
    # Test pour le 3 septembre 2025 (mardi)
    test_date = datetime(2025, 9, 3)
    start_of_day = test_date.replace(hour=8, minute=0, second=0, microsecond=0)
    end_of_day = test_date.replace(hour=18, minute=0, second=0, microsecond=0)
    
    print(f"=== TEST GÉNÉRATION CRÉNEAUX ===")
    print(f"Date: {test_date.strftime('%Y-%m-%d %A')}")
    print(f"Service ID: 1")
    
    # Appel direct à l'API
    slots = booking_service.get_available_slots(1, start_of_day, end_of_day)
    
    print(f"\nCréneaux disponibles: {len(slots)}")
    for i, slot in enumerate(slots, 1):
        start = datetime.fromisoformat(slot['start_time'])
        end = datetime.fromisoformat(slot['end_time'])
        print(f"  {i}. {start.strftime('%H:%M')} - {end.strftime('%H:%M')}")
    
    # Attendu : 6 créneaux (9h, 10h, 11h, 14h, 15h, 16h)
    expected_slots = ['09:00', '10:00', '11:00', '14:00', '15:00', '16:00']
    print(f"\nCréneaux attendus: {len(expected_slots)}")
    for i, slot_time in enumerate(expected_slots, 1):
        print(f"  {i}. {slot_time} - {datetime.strptime(slot_time, '%H:%M').replace(hour=datetime.strptime(slot_time, '%H:%M').hour + 1).strftime('%H:%M')}")
    
    if len(slots) != len(expected_slots):
        print(f"\n⚠️  PROBLÈME: {len(slots)} créneaux générés au lieu de {len(expected_slots)}")
    else:
        print(f"\n✅ Nombre correct de créneaux générés")
    
    db.close()

if __name__ == "__main__":
    debug_simple()
