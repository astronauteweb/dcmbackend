#!/usr/bin/env python3
"""
Debug spécifique de la logique de vérification des praticiens disponibles
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import get_db
from app.booking_service import BookingService
from app.models import Service, Practitioner
from app.availability_service import AvailabilityService

def debug_practitioner_availability():
    """Debug détaillé de la vérification de disponibilité des praticiens"""
    
    db = next(get_db())
    
    print("=== DEBUG VÉRIFICATION PRATICIENS ===")
    
    # Test avec un créneau spécifique : mardi 3 septembre 2025, 10h00-11h00
    test_date = datetime(2025, 9, 3, 10, 0)  # 10h00
    service_id = 1
    
    # Récupérer le service
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        print("❌ Service non trouvé")
        return
    
    print(f"Service: {service.name}")
    print(f"Durée: {service.duration_minutes}min")
    print(f"Buffer avant: {service.buffer_before_minutes}min") 
    print(f"Buffer après: {service.buffer_after_minutes}min")
    
    # Calculer les heures avec buffers
    slot_start = test_date
    slot_end = slot_start + timedelta(minutes=service.duration_minutes)
    buffer_start = slot_start - timedelta(minutes=service.buffer_before_minutes)
    buffer_end = slot_end + timedelta(minutes=service.buffer_after_minutes)
    
    print(f"\nCréneau testé:")
    print(f"  Slot: {slot_start.strftime('%H:%M')} - {slot_end.strftime('%H:%M')}")
    print(f"  Avec buffers: {buffer_start.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')}")
    
    # Récupérer les praticiens
    practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
    print(f"\nPraticiens actifs: {len(practitioners)}")
    
    # Tester chaque praticien
    booking_service = BookingService(db)
    availability_service = AvailabilityService(db)
    
    for pract in practitioners:
        print(f"\n--- Praticien {pract.name} (ID: {pract.id}) ---")
        
        # 1. Vérifier les disponibilités effectives
        effective_availabilities = availability_service.get_effective_availability_for_date(
            pract.id, test_date.date()
        )
        print(f"Disponibilités effectives: {len(effective_availabilities)}")
        
        for avail in effective_availabilities:
            print(f"  {avail.start_datetime.strftime('%H:%M')}-{avail.end_datetime.strftime('%H:%M')} ({avail.type})")
        
        # 2. Tester la vérification manuelle de couverture
        has_coverage = False
        for avail in effective_availabilities:
            if avail.type.value == 'OPEN':
                covers_start = avail.start_datetime <= buffer_start
                covers_end = avail.end_datetime >= buffer_end
                
                print(f"  Test couverture {avail.start_datetime.strftime('%H:%M')}-{avail.end_datetime.strftime('%H:%M')}:")
                print(f"    {avail.start_datetime} <= {buffer_start} = {covers_start}")
                print(f"    {avail.end_datetime} >= {buffer_end} = {covers_end}")
                print(f"    Couvert: {covers_start and covers_end}")
                
                if covers_start and covers_end:
                    has_coverage = True
                    break
        
        # 3. Tester avec la méthode du booking service
        is_available = booking_service._is_practitioner_available(pract.id, buffer_start, buffer_end)
        
        print(f"Résultat final:")
        print(f"  Couverture manuelle: {has_coverage}")
        print(f"  Méthode booking_service: {is_available}")
        
        if has_coverage != is_available:
            print(f"  ⚠️  INCOHÉRENCE DÉTECTÉE!")
    
    # 4. Test de génération complète
    print(f"\n=== TEST GÉNÉRATION COMPLÈTE ===")
    start_of_day = test_date.replace(hour=8, minute=0, second=0, microsecond=0)
    end_of_day = test_date.replace(hour=18, minute=0, second=0, microsecond=0)
    
    slots = booking_service.get_available_slots(service_id, start_of_day, end_of_day)
    print(f"Créneaux générés: {len(slots)}")
    
    if len(slots) == 0:
        print("❌ Aucun créneau généré")
        
        # Test manuel de la boucle de génération
        print("\nTest manuel de la boucle:")
        current_time = start_of_day
        slot_count = 0
        
        while current_time + timedelta(minutes=service.duration_minutes + service.buffer_before_minutes + service.buffer_after_minutes) <= end_of_day:
            slot_start = current_time
            slot_end = current_time + timedelta(minutes=service.duration_minutes)
            buffer_start = slot_start - timedelta(minutes=service.buffer_before_minutes)
            buffer_end = slot_end + timedelta(minutes=service.buffer_after_minutes)
            
            # Test si au moins un praticien est disponible
            available_practitioners = []
            for pract in practitioners:
                if booking_service._is_practitioner_available(pract.id, buffer_start, buffer_end):
                    available_practitioners.append(pract.name)
            
            if len(available_practitioners) > 0:
                print(f"  {slot_start.strftime('%H:%M')}-{slot_end.strftime('%H:%M')}: ✅ {available_practitioners}")
                slot_count += 1
            else:
                print(f"  {slot_start.strftime('%H:%M')}-{slot_end.strftime('%H:%M')}: ❌ Aucun praticien")
            
            current_time += timedelta(minutes=60)  # Intervalle d'1 heure
        
        print(f"Créneaux manuels trouvés: {slot_count}")
    
    db.close()

if __name__ == "__main__":
    debug_practitioner_availability()
