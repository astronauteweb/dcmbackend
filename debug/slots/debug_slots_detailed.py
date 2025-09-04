#!/usr/bin/env python3
"""
Debug détaillé pour comprendre pourquoi get_available_slots retourne un tableau vide
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import get_db
from app.booking_service import BookingService
from app.models import Service, Practitioner, Availability
from app.availability_service import AvailabilityService

def debug_slots_generation():
    """Debug étape par étape de la génération des créneaux"""
    
    # Get database session
    db = next(get_db())
    
    print("=== DEBUG GÉNÉRATION CRÉNEAUX ===")
    
    # 1. Vérifier les services
    services = db.query(Service).filter(Service.is_active == True).all()
    print(f"1. Services actifs: {len(services)}")
    for service in services:
        print(f"   - ID {service.id}: {service.name} ({service.duration_minutes}min)")
    
    if not services:
        print("❌ Aucun service actif trouvé")
        return
    
    # 2. Vérifier les praticiens
    practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
    print(f"\n2. Praticiens actifs: {len(practitioners)}")
    for pract in practitioners:
        print(f"   - ID {pract.id}: {pract.name}")
    
    if not practitioners:
        print("❌ Aucun praticien actif trouvé")
        return
    
    # 3. Vérifier les disponibilités en base
    availabilities = db.query(Availability).all()
    print(f"\n3. Disponibilités en base: {len(availabilities)}")
    for avail in availabilities[:5]:  # Limiter à 5 pour lisibilité
        print(f"   - Praticien {avail.practitioner_id}: {avail.start_datetime} - {avail.end_datetime} ({avail.type})")
    
    # 4. Test de génération de créneaux pour service 1
    service_id = 1
    test_date = datetime(2025, 9, 3)  # Mardi
    start_of_day = test_date.replace(hour=8, minute=0, second=0, microsecond=0)
    end_of_day = test_date.replace(hour=18, minute=0, second=0, microsecond=0)
    
    print(f"\n4. Test génération créneaux pour service {service_id}")
    print(f"   Date: {test_date.strftime('%Y-%m-%d %A')}")
    print(f"   Plage: {start_of_day} -> {end_of_day}")
    
    # 5. Vérifier les disponibilités effectives pour cette date
    availability_service = AvailabilityService(db)
    for pract in practitioners:
        effective = availability_service.get_effective_availability_for_date(pract.id, test_date.date())
        print(f"\n   Praticien {pract.name} ({pract.id}):")
        print(f"     Disponibilités effectives: {len(effective)}")
        for avail in effective:
            print(f"       {avail.start_datetime.strftime('%H:%M')}-{avail.end_datetime.strftime('%H:%M')} ({avail.type})")
    
    # 6. Test de la génération de créneaux
    booking_service = BookingService(db)
    slots = booking_service.get_available_slots(service_id, start_of_day, end_of_day)
    
    print(f"\n5. Résultat génération créneaux:")
    print(f"   Créneaux générés: {len(slots)}")
    
    if len(slots) == 0:
        print("   ❌ AUCUN CRÉNEAU GÉNÉRÉ - Analysons pourquoi...")
        
        # Debug détaillé de la logique
        service = db.query(Service).filter(Service.id == service_id).first()
        if not service:
            print("   ❌ Service introuvable")
            return
        
        print(f"   Service: {service.name}")
        print(f"   Durée: {service.duration_minutes}min")
        print(f"   Buffer avant: {service.buffer_before_minutes}min")
        print(f"   Buffer après: {service.buffer_after_minutes}min")
        print(f"   Praticiens requis: {service.requires_practitioners}")
        
        # Test manuel d'un créneau
        test_slot_start = datetime(2025, 9, 3, 10, 0)  # 10h00
        test_slot_end = test_slot_start + timedelta(minutes=service.duration_minutes)
        buffer_start = test_slot_start - timedelta(minutes=service.buffer_before_minutes)
        buffer_end = test_slot_end + timedelta(minutes=service.buffer_after_minutes)
        
        print(f"\n   Test créneau 10h00:")
        print(f"     Créneau: {test_slot_start.strftime('%H:%M')} - {test_slot_end.strftime('%H:%M')}")
        print(f"     Avec buffers: {buffer_start.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')}")
        
        # Tester la disponibilité pour chaque praticien
        for pract in practitioners:
            is_available = booking_service._is_practitioner_available(pract.id, buffer_start, buffer_end)
            print(f"     Praticien {pract.name}: {'✅ Disponible' if is_available else '❌ Non disponible'}")
    
    else:
        print("   ✅ Créneaux générés avec succès")
        for slot in slots[:3]:
            print(f"     - {slot['start_time']} -> {slot['end_time']}")
    
    db.close()

if __name__ == "__main__":
    debug_slots_generation()
