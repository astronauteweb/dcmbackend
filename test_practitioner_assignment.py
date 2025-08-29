"""
Test pour vérifier l'assignation des praticiens lors de la création de booking
"""
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Practitioner, Service, Availability, AvailabilityType, Booking, BookingStatus
from app.booking_service import BookingService

# Configuration test database
engine = create_engine("sqlite:///./test_practitioner_assignment.db", connect_args={"check_same_thread": False})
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
    
    print("🧪 TEST - Assignation des praticiens")
    
    # 1. Créer des praticiens
    practitioner1 = Practitioner(name="Marie Test", email="marie@test.fr", is_active=True)
    practitioner2 = Practitioner(name="Jean Test", email="jean@test.fr", is_active=True)
    
    db.add(practitioner1)
    db.add(practitioner2)
    db.commit()
    db.refresh(practitioner1)
    db.refresh(practitioner2)
    
    print(f"✅ Praticiens créés: {practitioner1.name} (ID: {practitioner1.id}), {practitioner2.name} (ID: {practitioner2.id})")
    
    # 2. Créer des services
    service_solo = Service(
        name="Service Solo",
        duration_minutes=60,
        requires_practitioners=1,
        buffer_before_minutes=0,
        buffer_after_minutes=0,
        is_active=True
    )
    
    service_duo = Service(
        name="Service Duo", 
        duration_minutes=90,
        requires_practitioners=2,
        buffer_before_minutes=0,
        buffer_after_minutes=0,
        is_active=True
    )
    
    db.add(service_solo)
    db.add(service_duo)
    db.commit()
    db.refresh(service_solo)
    db.refresh(service_duo)
    
    print(f"✅ Services créés: Solo (ID: {service_solo.id}), Duo (ID: {service_duo.id})")
    
    # 3. Créer des disponibilités pour aujourd'hui
    today = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    
    # Disponibilité pour praticien 1
    availability1 = Availability(
        practitioner_id=practitioner1.id,
        start_datetime=today,
        end_datetime=today.replace(hour=17),
        type=AvailabilityType.OPEN,
        is_recurring=False
    )
    
    # Disponibilité pour praticien 2
    availability2 = Availability(
        practitioner_id=practitioner2.id,
        start_datetime=today,
        end_datetime=today.replace(hour=17),
        type=AvailabilityType.OPEN,
        is_recurring=False
    )
    
    db.add(availability1)
    db.add(availability2)
    db.commit()
    
    print(f"✅ Disponibilités créées pour les 2 praticiens: 9h-17h")
    
    # 4. Tester BookingService
    booking_service = BookingService(db)
    
    # Test 1: Service solo
    print(f"\n🔍 Test 1: Service SOLO")
    start_time = today.replace(hour=10)
    end_time = start_time + timedelta(minutes=service_solo.duration_minutes)
    
    assigned_solo = booking_service.assign_practitioners_for_booking(
        service_solo.id, start_time, end_time
    )
    
    print(f"   Praticiens assignés: {assigned_solo}")
    print(f"   Nombre attendu: 1, Nombre obtenu: {len(assigned_solo) if assigned_solo else 0}")
    
    if assigned_solo:
        print(f"   ✅ Assignation solo réussie")
        
        # Créer le booking
        booking_solo = Booking(
            service_id=service_solo.id,
            start_datetime=start_time,
            end_datetime=end_time,
            status=BookingStatus.CONFIRMED,
            customer_name="Client Solo",
            customer_email="solo@test.com",
            created_at=datetime.utcnow()
        )
        
        db.add(booking_solo)
        db.flush()
        
        # Assigner les praticiens
        practitioners = db.query(Practitioner).filter(
            Practitioner.id.in_(assigned_solo)
        ).all()
        booking_solo.practitioners = practitioners
        
        db.commit()
        db.refresh(booking_solo)
        
        print(f"   Booking créé avec {len(booking_solo.practitioners)} praticien(s)")
        for p in booking_solo.practitioners:
            print(f"     - {p.name} (ID: {p.id})")
    else:
        print(f"   ❌ Échec assignation solo")
    
    # Test 2: Service duo
    print(f"\n🔍 Test 2: Service DUO")
    start_time_duo = today.replace(hour=14)
    end_time_duo = start_time_duo + timedelta(minutes=service_duo.duration_minutes)
    
    assigned_duo = booking_service.assign_practitioners_for_booking(
        service_duo.id, start_time_duo, end_time_duo
    )
    
    print(f"   Praticiens assignés: {assigned_duo}")
    print(f"   Nombre attendu: 2, Nombre obtenu: {len(assigned_duo) if assigned_duo else 0}")
    
    if assigned_duo and len(assigned_duo) == 2:
        print(f"   ✅ Assignation duo réussie")
        
        # Créer le booking
        booking_duo = Booking(
            service_id=service_duo.id,
            start_datetime=start_time_duo,
            end_datetime=end_time_duo,
            status=BookingStatus.CONFIRMED,
            customer_name="Client Duo",
            customer_email="duo@test.com",
            created_at=datetime.utcnow()
        )
        
        db.add(booking_duo)
        db.flush()
        
        # Assigner les praticiens
        practitioners = db.query(Practitioner).filter(
            Practitioner.id.in_(assigned_duo)
        ).all()
        booking_duo.practitioners = practitioners
        
        db.commit()
        db.refresh(booking_duo)
        
        print(f"   Booking créé avec {len(booking_duo.practitioners)} praticien(s)")
        for p in booking_duo.practitioners:
            print(f"     - {p.name} (ID: {p.id})")
    else:
        print(f"   ❌ Échec assignation duo")
    
    # 5. Vérifier tous les bookings
    print(f"\n📋 Résumé des bookings créés:")
    all_bookings = db.query(Booking).all()
    for booking in all_bookings:
        print(f"   - Booking ID {booking.id}: {len(booking.practitioners)} praticien(s)")
        for p in booking.practitioners:
            print(f"     * {p.name}")

except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()

finally:
    db.close()
