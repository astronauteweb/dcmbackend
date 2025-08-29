"""
Test pour reproduire le bug des créneaux bloqués avant un booking
"""
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Practitioner, Service, Availability, AvailabilityType, Booking, BookingStatus
from app.booking_service import BookingService

# Configuration test database
engine = create_engine("sqlite:///./test_slot_bug.db", connect_args={"check_same_thread": False})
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
    
    print("🧪 TEST - Bug créneaux bloqués avant booking")
    
    # Créer un praticien
    practitioner = Practitioner(
        name="Marie Test",
        email="marie@test.fr",
        is_active=True
    )
    db.add(practitioner)
    db.commit()
    db.refresh(practitioner)
    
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
    
    # Créer une disponibilité 9h-17h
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
    
    print(f"✅ Setup: Praticien, service, disponibilité 9h-17h")
    
    # Tester BookingService
    booking_service = BookingService(db)
    
    # 1. Vérifier créneaux AVANT booking
    start_date = today.replace(hour=8)
    end_date = today.replace(hour=18)
    
    slots_before = booking_service.get_available_slots(service.id, start_date, end_date)
    print(f"\n📅 Créneaux AVANT booking: {len(slots_before)}")
    
    # Afficher les créneaux par heure
    for slot in slots_before:
        slot_time = datetime.fromisoformat(slot['start_time'])
        print(f"   - {slot_time.strftime('%H:%M')}")
    
    # 2. Créer un booking à 14h
    booking_start = today.replace(hour=14)
    booking_end = today.replace(hour=15)
    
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
    
    print(f"\n✅ Booking créé: 14h-15h")
    
    # 3. Vérifier créneaux APRÈS booking
    slots_after = booking_service.get_available_slots(service.id, start_date, end_date)
    print(f"\n📅 Créneaux APRÈS booking: {len(slots_after)}")
    
    # Afficher les créneaux par heure
    for slot in slots_after:
        slot_time = datetime.fromisoformat(slot['start_time'])
        print(f"   - {slot_time.strftime('%H:%M')}")
    
    # 4. Analyser le problème
    print(f"\n🔍 Analyse:")
    print(f"   Créneaux perdus: {len(slots_before) - len(slots_after)}")
    
    # Vérifier spécifiquement les créneaux 9h-13h (avant le booking)
    morning_slots_before = [s for s in slots_before if datetime.fromisoformat(s['start_time']).hour < 14]
    morning_slots_after = [s for s in slots_after if datetime.fromisoformat(s['start_time']).hour < 14]
    
    print(f"   Créneaux matinaux AVANT: {len(morning_slots_before)}")
    print(f"   Créneaux matinaux APRÈS: {len(morning_slots_after)}")
    
    if len(morning_slots_after) < len(morning_slots_before):
        print(f"   ❌ BUG CONFIRMÉ: Les créneaux avant 14h ont disparu!")
    else:
        print(f"   ✅ OK: Les créneaux avant 14h sont préservés")
    
    # 5. Test manuel de disponibilité
    print(f"\n🔧 Test manuel _is_practitioner_available:")
    test_times = [
        (today.replace(hour=10), today.replace(hour=11)),  # 10h-11h
        (today.replace(hour=13), today.replace(hour=14)),  # 13h-14h  
        (today.replace(hour=14), today.replace(hour=15)),  # 14h-15h (conflit)
        (today.replace(hour=15), today.replace(hour=16)),  # 15h-16h
    ]
    
    for start, end in test_times:
        available = booking_service._is_practitioner_available(practitioner.id, start, end)
        print(f"   {start.strftime('%H:%M')}-{end.strftime('%H:%M')}: {available}")

except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()

finally:
    db.close()
