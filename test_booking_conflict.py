"""
Test pour reproduire le bug des bookings qui ne bloquent pas les créneaux.
"""
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Practitioner, Service, Availability, AvailabilityType, Booking, BookingStatus
from app.booking_service import BookingService

# Configuration test database
engine = create_engine("sqlite:///./test_booking_conflict.db", connect_args={"check_same_thread": False})
Base.metadata.create_all(bind=engine)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

try:
    # Nettoyer la base
    db.query(Booking).delete()
    db.query(Availability).delete()
    db.query(Service).delete()
    db.query(Practitioner).delete()
    db.commit()
    
    # Créer un praticien
    practitioner = Practitioner(
        name="Marie Test",
        email="marie@test.fr",
        is_active=True
    )
    db.add(practitioner)
    db.commit()
    db.refresh(practitioner)
    
    print(f"✅ Praticien créé: {practitioner.name} (ID: {practitioner.id})")
    
    # Créer un service
    service = Service(
        name="Test Service",
        duration_minutes=60,
        requires_practitioners=1,
        buffer_before_minutes=0,
        buffer_after_minutes=0,
        is_active=True
    )
    db.add(service)
    db.commit()
    db.refresh(service)
    
    print(f"✅ Service créé: {service.name} (ID: {service.id})")
    
    # Créer une disponibilité pour aujourd'hui 9h-17h
    today = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    availability = Availability(
        practitioner_id=practitioner.id,
        start_datetime=today,
        end_datetime=today.replace(hour=17),
        type=AvailabilityType.OPEN,
        is_recurring=False
    )
    db.add(availability)
    db.commit()
    
    print(f"✅ Disponibilité créée: {today.strftime('%Y-%m-%d %H:%M')} - {today.replace(hour=17).strftime('%H:%M')}")
    
    # Tester BookingService
    booking_service = BookingService(db)
    
    # 1. Vérifier les créneaux disponibles AVANT booking
    start_date = today.replace(hour=8)
    end_date = today.replace(hour=18)
    
    slots_before = booking_service.get_available_slots(service.id, start_date, end_date)
    print(f"\n📅 Créneaux disponibles AVANT booking: {len(slots_before)}")
    if slots_before:
        print(f"   Premier créneau: {slots_before[0]['start_time']}")
        print(f"   Dernier créneau: {slots_before[-1]['start_time']}")
    
    # 2. Créer un booking à 10h-11h
    booking_start = today.replace(hour=10)
    booking_end = today.replace(hour=11)
    
    booking = Booking(
        service_id=service.id,
        start_datetime=booking_start,
        end_datetime=booking_end,
        status=BookingStatus.CONFIRMED,
        customer_name="Test Client",
        customer_email="test@example.com",
        created_at=datetime.utcnow()
    )
    db.add(booking)
    db.flush()
    
    # Assigner le praticien
    booking.practitioners = [practitioner]
    db.commit()
    db.refresh(booking)
    
    print(f"\n✅ Booking créé: {booking_start.strftime('%H:%M')} - {booking_end.strftime('%H:%M')} (ID: {booking.id})")
    print(f"   Praticiens assignés: {[p.name for p in booking.practitioners]}")
    
    # 3. Vérifier les créneaux disponibles APRÈS booking
    slots_after = booking_service.get_available_slots(service.id, start_date, end_date)
    print(f"\n📅 Créneaux disponibles APRÈS booking: {len(slots_after)}")
    
    # 4. Vérifier si le créneau 10h-11h est encore disponible
    conflict_slot = None
    for slot in slots_after:
        slot_start = datetime.fromisoformat(slot['start_time'])
        if slot_start.hour == 10:
            conflict_slot = slot
            break
    
    if conflict_slot:
        print(f"❌ BUG DÉTECTÉ: Le créneau 10h est encore disponible alors qu'il devrait être bloqué!")
        print(f"   Créneau en conflit: {conflict_slot['start_time']}")
    else:
        print(f"✅ Correct: Le créneau 10h n'est plus disponible")
    
    # 5. Test manuel de _is_practitioner_available
    print(f"\n🔍 Test manuel _is_practitioner_available:")
    test_start = booking_start
    test_end = booking_end
    
    is_available = booking_service._is_practitioner_available(
        practitioner.id, test_start, test_end
    )
    print(f"   Praticien disponible 10h-11h: {is_available}")
    
    # 6. Vérifier les bookings en base
    existing_bookings = db.query(Booking).filter(
        Booking.status == BookingStatus.CONFIRMED
    ).all()
    print(f"\n📋 Bookings en base: {len(existing_bookings)}")
    for b in existing_bookings:
        print(f"   - {b.start_datetime.strftime('%H:%M')}-{b.end_datetime.strftime('%H:%M')} (Praticiens: {len(b.practitioners)})")

except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()

finally:
    db.close()
