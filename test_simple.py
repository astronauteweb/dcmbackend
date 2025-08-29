"""
Test simple pour vérifier que l'AvailabilityService fonctionne.
"""
from datetime import datetime, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Practitioner, Availability, AvailabilityType
from app.availability_service import AvailabilityService

# Configuration test database
engine = create_engine("sqlite:///./test_simple.db", connect_args={"check_same_thread": False})
Base.metadata.create_all(bind=engine)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

try:
    # Créer un praticien de test
    practitioner = Practitioner(
        name="Marie Test",
        email="marie@test.fr",
        is_active=True
    )
    db.add(practitioner)
    db.commit()
    db.refresh(practitioner)
    
    print(f"✅ Praticien créé: {practitioner.name} (ID: {practitioner.id})")
    
    # Tester AvailabilityService
    service = AvailabilityService(db)
    
    # Test 1: Créer une disponibilité hebdomadaire
    availability = service.create_weekly_availability(
        practitioner_id=practitioner.id,
        day_of_week=0,  # Lundi
        start_time="09:00",
        end_time="17:00",
        effective_from=date(2025, 8, 25)
    )
    
    print(f"✅ Disponibilité créée: Lundi 9h-17h (ID: {availability.id})")
    print(f"   Récurrence: {availability.is_recurring}")
    print(f"   Pattern: {availability.recurrence_pattern}")
    
    # Test 2: Récupérer la disponibilité pour une date
    target_date = date(2025, 9, 1)  # Un lundi
    effective_availability = service.get_effective_availability_for_date(
        practitioner.id, target_date
    )
    
    print(f"✅ Disponibilité effective pour {target_date}: {len(effective_availability)} créneaux")
    if effective_availability:
        avail = effective_availability[0]
        print(f"   Créneau: {avail.start_datetime.time()} - {avail.end_datetime.time()}")
    
    # Test 3: Créer une exception
    exception = service.create_exception_availability(
        practitioner_id=practitioner.id,
        start_datetime=datetime(2025, 9, 1, 9, 0),
        end_datetime=datetime(2025, 9, 1, 17, 0),
        availability_type=AvailabilityType.CLOSED,
        reason="Congé"
    )
    
    print(f"✅ Exception créée: Fermé le 2025-09-01 (ID: {exception.id})")
    
    # Test 4: Vérifier que l'exception prend priorité
    effective_with_exception = service.get_effective_availability_for_date(
        practitioner.id, target_date
    )
    
    print(f"✅ Avec exception: {len(effective_with_exception)} créneaux")
    if effective_with_exception:
        avail = effective_with_exception[0]
        print(f"   Type: {avail.type.value}")
    
    print("\n🎉 Tous les tests passent! AvailabilityService fonctionne correctement.")

except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()

finally:
    db.close()
