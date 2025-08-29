"""
Test pour valider la correction du bug de détection des conflits.
"""
from datetime import datetime
from sqlalchemy.orm import sessionmaker
from app.db import engine
from app.models import Base, Practitioner, Service, Booking, BookingStatus
from app.booking_service import BookingService

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

try:
    print("🧪 Test de validation de la correction des conflits")
    print("=" * 55)
    
    # 1. Vérifier qu'il y a bien une réservation le 25/08 de 10h-11h
    existing_booking = db.query(Booking).filter(
        Booking.start_datetime == datetime(2025, 8, 25, 10, 0),
        Booking.end_datetime == datetime(2025, 8, 25, 11, 0)
    ).first()
    
    if existing_booking:
        print(f"✅ Réservation trouvée: {existing_booking.customer_name}")
        print(f"   Dates: {existing_booking.start_datetime} -> {existing_booking.end_datetime}")
        print(f"   Praticiens: {[p.id for p in existing_booking.practitioners]}")
    else:
        print("❌ Aucune réservation trouvée pour le 25/08 10h-11h")
        print("   Créons une réservation de test...")
        
        # Créer une réservation de test
        service = db.query(Service).first()
        practitioner = db.query(Practitioner).first()
        
        test_booking = Booking(
            service_id=service.id,
            start_datetime=datetime(2025, 8, 25, 10, 0),
            end_datetime=datetime(2025, 8, 25, 11, 0),
            status=BookingStatus.CONFIRMED,
            customer_name="Test Client",
            customer_email="test@example.com",
            created_at=datetime.utcnow()
        )
        test_booking.practitioners = [practitioner]
        
        db.add(test_booking)
        db.commit()
        print(f"✅ Réservation de test créée (ID: {test_booking.id})")
    
    # 2. Tester la détection de conflit avec la nouvelle logique
    service = BookingService(db)
    
    # Test: le créneau 10h-11h devrait être indisponible
    is_available_1000 = service._is_practitioner_available(
        1, 
        datetime(2025, 8, 25, 10, 0), 
        datetime(2025, 8, 25, 11, 0)
    )
    
    print(f"\n🔍 Test de disponibilité:")
    print(f"   Créneau 10h-11h disponible: {is_available_1000}")
    
    if is_available_1000:
        print("   ❌ ERREUR: Le créneau devrait être indisponible!")
    else:
        print("   ✅ CORRECT: Le créneau est bien bloqué")
    
    # Test: un créneau adjacent devrait être disponible
    is_available_1100 = service._is_practitioner_available(
        1,
        datetime(2025, 8, 25, 11, 0),
        datetime(2025, 8, 25, 12, 0)
    )
    
    print(f"   Créneau 11h-12h disponible: {is_available_1100}")
    
    # 3. Tester get_available_slots
    print(f"\n🎯 Test des créneaux disponibles:")
    slots = service.get_available_slots(
        service_id=1,
        start_date=datetime(2025, 8, 25, 8, 0),
        end_date=datetime(2025, 8, 25, 18, 0)
    )
    
    slots_10h = [s for s in slots if s['start_time'].startswith('2025-08-25T10:00')]
    
    print(f"   Total créneaux: {len(slots)}")
    print(f"   Créneaux à 10h00: {len(slots_10h)}")
    
    if len(slots_10h) > 0:
        print("   ❌ ERREUR: Le créneau 10h00 ne devrait pas être disponible!")
    else:
        print("   ✅ CORRECT: Le créneau 10h00 est bien bloqué")
    
    # Afficher quelques créneaux pour vérification
    print(f"\n📋 Premiers créneaux disponibles:")
    for i, slot in enumerate(slots[:5]):
        time_str = slot['start_time'][11:16]  # HH:MM
        print(f"   {i+1}. {time_str}")

except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()

finally:
    db.close()
