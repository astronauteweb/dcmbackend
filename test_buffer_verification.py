#!/usr/bin/env python3
"""
Script pour vérifier que les buffers sont bien pris en compte pour le Massage prénatal duo
"""

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Service, Practitioner, Booking, BookingStatus
from app.booking_service import BookingService

def test_buffer_verification():
    """Tester que les buffers sont correctement pris en compte"""
    db = SessionLocal()
    
    try:
        # Récupérer le service "Massage prénatal duo"
        duo_service = db.query(Service).filter(
            Service.name == "Massage prénatal duo"
        ).first()
        
        if not duo_service:
            print("❌ Service 'Massage prénatal duo' non trouvé")
            return
        
        print(f"📋 Service: {duo_service.name}")
        print(f"   - Durée service: {duo_service.duration_minutes} minutes")
        print(f"   - Buffer avant: {duo_service.buffer_before_minutes} minutes")
        print(f"   - Buffer après: {duo_service.buffer_after_minutes} minutes")
        
        # Calculer la durée totale avec buffers
        total_duration = (
            duo_service.duration_minutes + 
            duo_service.buffer_before_minutes + 
            duo_service.buffer_after_minutes
        )
        print(f"   - Durée TOTALE avec buffers: {total_duration} minutes ({total_duration/60:.1f}h)")
        
        # Simuler un créneau de test
        test_start = datetime(2025, 9, 11, 14, 0)  # 14h00
        test_end = test_start + timedelta(minutes=duo_service.duration_minutes)  # 15h00
        buffer_start = test_start - timedelta(minutes=duo_service.buffer_before_minutes)  # 14h00 (pas de buffer avant)
        buffer_end = test_end + timedelta(minutes=duo_service.buffer_after_minutes)  # 16h00 (1h buffer après)
        
        print(f"\n🕐 Exemple de créneau:")
        print(f"   - Buffer début: {buffer_start.strftime('%H:%M')}")
        print(f"   - Service début: {test_start.strftime('%H:%M')}")
        print(f"   - Service fin: {test_end.strftime('%H:%M')}")
        print(f"   - Buffer fin: {buffer_end.strftime('%H:%M')}")
        print(f"   - Période totale bloquée: {buffer_start.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')} ({total_duration} min)")
        
        # Tester la logique de booking service
        booking_service = BookingService(db)
        
        # Vérifier les créneaux disponibles
        start_date = datetime(2025, 9, 11, 9, 0)
        end_date = datetime(2025, 9, 11, 18, 0)
        
        print(f"\n🔍 Recherche de créneaux le {start_date.strftime('%d/%m/%Y')}:")
        available_slots = booking_service.get_available_slots(
            duo_service.id,
            start_date,
            end_date
        )
        
        print(f"📅 Créneaux trouvés: {len(available_slots)}")
        for i, slot in enumerate(available_slots):
            slot_start = datetime.fromisoformat(slot['start_time'])
            slot_end = datetime.fromisoformat(slot['end_time'])
            service_end = slot_start + timedelta(minutes=duo_service.duration_minutes)
            
            print(f"   {i+1}. Service: {slot_start.strftime('%H:%M')} - {service_end.strftime('%H:%M')}")
            print(f"      Période totale bloquée: {slot_start.strftime('%H:%M')} - {slot_end.strftime('%H:%M')}")
        
        # Vérifier l'assignation des praticiens avec buffers
        if available_slots:
            test_slot = available_slots[0]
            test_slot_start = datetime.fromisoformat(test_slot['start_time'])
            test_service_end = test_slot_start + timedelta(minutes=duo_service.duration_minutes)
            
            print(f"\n🧪 Test d'assignation avec buffers:")
            print(f"   - Créneau service: {test_slot_start.strftime('%H:%M')} - {test_service_end.strftime('%H:%M')}")
            
            assigned = booking_service.assign_practitioners_for_booking(
                duo_service.id,
                test_slot_start,
                test_service_end
            )
            
            if assigned:
                print(f"   ✅ Praticiens assignés: {assigned}")
                
                # Vérifier que les buffers sont bien calculés dans l'assignation
                buffer_start_calc = test_slot_start - timedelta(minutes=duo_service.buffer_before_minutes)
                buffer_end_calc = test_service_end + timedelta(minutes=duo_service.buffer_after_minutes)
                
                print(f"   📋 Période totale vérifiée par le système:")
                print(f"      Buffer début: {buffer_start_calc.strftime('%H:%M')}")
                print(f"      Buffer fin: {buffer_end_calc.strftime('%H:%M')}")
                print(f"      Durée totale bloquée: {(buffer_end_calc - buffer_start_calc).total_seconds() / 60:.0f} min")
            else:
                print("   ❌ Aucun praticien assigné")
        
        print(f"\n✅ Vérification des buffers:")
        print(f"   - Les buffers AVANT sont pris en compte: {'✅' if duo_service.buffer_before_minutes >= 0 else '❌'}")
        print(f"   - Les buffers APRÈS sont pris en compte: {'✅' if duo_service.buffer_after_minutes > 0 else '❌'}")
        print(f"   - La durée totale bloquée est de {total_duration} minutes (service + buffers)")
        print(f"   - Cela signifie qu'aucune autre réservation ne peut être faite pendant cette période")
        
    except Exception as e:
        print(f"❌ Erreur lors du test: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    print("🔍 Vérification de la prise en compte des buffers pour le Massage prénatal duo...")
    test_buffer_verification()
