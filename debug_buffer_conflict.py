#!/usr/bin/env python3
"""
Script pour déboguer le conflit de buffers - pourquoi 11h est disponible pour Massage prénatal duo
alors que les praticiens sont occupés
"""

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Service, Practitioner, Booking, BookingStatus
from app.booking_service import BookingService

def debug_buffer_conflict():
    """Déboguer le conflit de buffers du 11/09 à 11h"""
    db = SessionLocal()
    
    try:
        print("🔍 ANALYSE DU CONFLIT DE BUFFERS - 11/09/2025 à 11h00")
        print("=" * 60)
        
        # Récupérer les services
        spa_bebe = db.query(Service).filter(Service.name == "Spa bébé").first()
        massage_prenatal = db.query(Service).filter(Service.name == "Massage prénatal").first()
        massage_duo = db.query(Service).filter(Service.name == "Massage prénatal duo").first()
        
        print(f"📋 Services trouvés:")
        print(f"   - Spa bébé: {spa_bebe.duration_minutes}min, buffer_after: {spa_bebe.buffer_after_minutes}min")
        print(f"   - Massage prénatal: {massage_prenatal.duration_minutes}min, buffer_after: {massage_prenatal.buffer_after_minutes}min")
        print(f"   - Massage prénatal duo: {massage_duo.duration_minutes}min, buffer_after: {massage_duo.buffer_after_minutes}min, praticiens: {massage_duo.requires_practitioners}")
        
        # Récupérer les réservations existantes du 11/09
        target_date = datetime(2025, 9, 11)
        existing_bookings = db.query(Booking).filter(
            Booking.start_datetime >= target_date.replace(hour=0),
            Booking.start_datetime < target_date.replace(hour=23, minute=59),
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING_HOLD])
        ).all()
        
        print(f"\n📅 Réservations existantes le {target_date.strftime('%d/%m/%Y')}:")
        for booking in existing_bookings:
            practitioners_names = [p.name for p in booking.practitioners]
            service_end = booking.start_datetime + timedelta(minutes=booking.service.duration_minutes)
            buffer_end = service_end + timedelta(minutes=booking.service.buffer_after_minutes)
            
            print(f"   - {booking.service.name}")
            print(f"     Service: {booking.start_datetime.strftime('%H:%M')} - {service_end.strftime('%H:%M')}")
            print(f"     Buffer: {service_end.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')}")
            print(f"     TOTAL BLOQUÉ: {booking.start_datetime.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')}")
            print(f"     Praticiens: {', '.join(practitioners_names)}")
            print()
        
        # Analyser le créneau 11h pour Massage prénatal duo
        test_slot_start = datetime(2025, 9, 11, 11, 0)
        test_slot_end = test_slot_start + timedelta(minutes=massage_duo.duration_minutes)
        buffer_start = test_slot_start - timedelta(minutes=massage_duo.buffer_before_minutes)
        buffer_end = test_slot_end + timedelta(minutes=massage_duo.buffer_after_minutes)
        
        print(f"🧪 ANALYSE CRÉNEAU 11H POUR MASSAGE PRÉNATAL DUO:")
        print(f"   - Service demandé: {test_slot_start.strftime('%H:%M')} - {test_slot_end.strftime('%H:%M')}")
        print(f"   - Période totale à vérifier: {buffer_start.strftime('%H:%M')} - {buffer_end.strftime('%H:%M')}")
        
        # Vérifier chaque praticien individuellement
        practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
        
        print(f"\n👥 VÉRIFICATION INDIVIDUELLE DES PRATICIENS:")
        booking_service = BookingService(db)
        
        for practitioner in practitioners:
            print(f"\n   🔍 {practitioner.name} (ID: {practitioner.id}):")
            
            # Vérifier disponibilité pour le créneau principal
            main_available = booking_service._is_practitioner_available_for_main_slot(
                practitioner.id, test_slot_start, test_slot_end
            )
            print(f"      Disponible pour créneau principal (11h-12h): {'✅' if main_available else '❌'}")
            
            # Vérifier conflits sur période complète avec buffers
            no_conflicts = booking_service._has_no_booking_conflicts(
                practitioner.id, buffer_start, buffer_end
            )
            print(f"      Pas de conflits sur période complète (11h-13h): {'✅' if no_conflicts else '❌'}")
            
            # Lister les réservations en conflit
            conflicting_bookings = db.query(Booking).join(
                Booking.practitioners
            ).filter(
                Practitioner.id == practitioner.id,
                Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING_HOLD]),
                Booking.start_datetime < buffer_end,
                Booking.end_datetime > buffer_start
            ).all()
            
            if conflicting_bookings:
                print(f"      ⚠️  Réservations en conflit:")
                for cb in conflicting_bookings:
                    cb_service_end = cb.start_datetime + timedelta(minutes=cb.service.duration_minutes)
                    cb_buffer_end = cb_service_end + timedelta(minutes=cb.service.buffer_after_minutes)
                    print(f"         - {cb.service.name}: {cb.start_datetime.strftime('%H:%M')}-{cb_buffer_end.strftime('%H:%M')}")
        
        # Tester l'assignation
        print(f"\n🎯 TEST D'ASSIGNATION:")
        assigned = booking_service.assign_practitioners_for_booking(
            massage_duo.id, test_slot_start, test_slot_end
        )
        
        if assigned:
            print(f"   ✅ Praticiens assignés: {assigned}")
            print(f"   ⚠️  PROBLÈME: Le système assigne des praticiens alors qu'ils ne devraient pas être disponibles!")
        else:
            print(f"   ❌ Aucun praticien assigné (comportement attendu)")
        
        # Vérifier les créneaux disponibles
        print(f"\n📋 CRÉNEAUX DISPONIBLES POUR MASSAGE PRÉNATAL DUO:")
        available_slots = booking_service.get_available_slots(
            massage_duo.id,
            datetime(2025, 9, 11, 9, 0),
            datetime(2025, 9, 11, 18, 0)
        )
        
        for i, slot in enumerate(available_slots):
            slot_start = datetime.fromisoformat(slot['start_time'])
            slot_end = datetime.fromisoformat(slot['end_time'])
            service_end = slot_start + timedelta(minutes=massage_duo.duration_minutes)
            
            print(f"   {i+1}. Service: {slot_start.strftime('%H:%M')}-{service_end.strftime('%H:%M')}, Total: {slot_start.strftime('%H:%M')}-{slot_end.strftime('%H:%M')}")
        
    except Exception as e:
        print(f"❌ Erreur lors du debug: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    debug_buffer_conflict()
