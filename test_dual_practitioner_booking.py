#!/usr/bin/env python3
"""
Script de test pour vérifier la logique de réservation du "Massage prénatal duo"
"""

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Service, Practitioner, Booking, BookingStatus
from app.booking_service import BookingService

def test_dual_practitioner_booking():
    """Tester la logique de réservation pour le massage prénatal duo"""
    db = SessionLocal()
    
    try:
        # Récupérer le service "Massage prénatal duo"
        duo_service = db.query(Service).filter(
            Service.name == "Massage prénatal duo"
        ).first()
        
        if not duo_service:
            print("❌ Service 'Massage prénatal duo' non trouvé")
            return
        
        print(f"✅ Service trouvé: {duo_service.name}")
        print(f"   - Durée: {duo_service.duration_minutes} minutes")
        print(f"   - Praticiens requis: {duo_service.requires_practitioners}")
        print(f"   - Buffer avant: {duo_service.buffer_before_minutes} min")
        print(f"   - Buffer après: {duo_service.buffer_after_minutes} min")
        
        # Récupérer les praticiens
        practitioners = db.query(Practitioner).filter(
            Practitioner.is_active == True
        ).all()
        
        print(f"\n📋 Praticiens disponibles: {len(practitioners)}")
        for p in practitioners:
            print(f"   - {p.name} (ID: {p.id})")
        
        # Tester la recherche de créneaux disponibles
        booking_service = BookingService(db)
        
        # Chercher des créneaux pour demain
        start_date = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
        end_date = start_date.replace(hour=18)
        
        print(f"\n🔍 Recherche de créneaux disponibles du {start_date.strftime('%d/%m/%Y %H:%M')} au {end_date.strftime('%d/%m/%Y %H:%M')}")
        
        available_slots = booking_service.get_available_slots(
            duo_service.id,
            start_date,
            end_date
        )
        
        print(f"📅 Créneaux trouvés: {len(available_slots)}")
        for i, slot in enumerate(available_slots[:5]):  # Afficher les 5 premiers
            start_time = datetime.fromisoformat(slot['start_time'])
            end_time = datetime.fromisoformat(slot['end_time'])
            print(f"   {i+1}. {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")
        
        # Tester l'assignation de praticiens pour un créneau
        if available_slots:
            test_slot = available_slots[0]
            test_start = datetime.fromisoformat(test_slot['start_time'])
            test_end = datetime.fromisoformat(test_slot['end_time'])
            
            # Calculer la fin réelle du service (sans buffer)
            service_end = test_start + timedelta(minutes=duo_service.duration_minutes)
            
            print(f"\n🧪 Test d'assignation pour le créneau {test_start.strftime('%H:%M')} - {service_end.strftime('%H:%M')}")
            
            assigned_practitioners = booking_service.assign_practitioners_for_booking(
                duo_service.id,
                test_start,
                service_end
            )
            
            if assigned_practitioners:
                print(f"✅ Praticiens assignés: {assigned_practitioners}")
                for p_id in assigned_practitioners:
                    practitioner = db.query(Practitioner).filter(Practitioner.id == p_id).first()
                    if practitioner:
                        print(f"   - {practitioner.name} (ID: {p_id})")
            else:
                print("❌ Aucun praticien n'a pu être assigné")
        else:
            print("⚠️  Aucun créneau disponible pour tester l'assignation")
        
        # Vérifier les réservations existantes
        existing_bookings = db.query(Booking).filter(
            Booking.service_id == duo_service.id,
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING_HOLD])
        ).all()
        
        print(f"\n📋 Réservations existantes pour ce service: {len(existing_bookings)}")
        for booking in existing_bookings:
            practitioners_names = [p.name for p in booking.practitioners]
            print(f"   - {booking.start_datetime.strftime('%d/%m/%Y %H:%M')} - {booking.end_datetime.strftime('%H:%M')}")
            print(f"     Praticiens: {', '.join(practitioners_names)}")
        
    except Exception as e:
        print(f"❌ Erreur lors du test: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    print("🧪 Test de la logique de réservation pour le Massage prénatal duo...")
    test_dual_practitioner_booking()
