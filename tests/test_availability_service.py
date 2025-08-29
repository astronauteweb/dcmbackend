import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Practitioner, Availability, AvailabilityType
from app.availability_service import AvailabilityService

# Configuration test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_availability.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture
def db_session():
    """Fixture pour créer une session de test."""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture
def sample_practitioner(db_session):
    """Fixture pour créer un praticien de test."""
    practitioner = Practitioner(
        name="Marie Test",
        email="marie@test.fr",
        is_active=True
    )
    db_session.add(practitioner)
    db_session.commit()
    db_session.refresh(practitioner)
    return practitioner

class TestAvailabilityService:
    
    def test_create_weekly_availability_success(self, db_session, sample_practitioner):
        """Test RED: Créer une disponibilité hebdomadaire."""
        service = AvailabilityService(db_session)
        
        # Lundi 9h-17h récurrent
        start_time = datetime(2025, 8, 25, 9, 0)  # Lundi
        end_time = datetime(2025, 8, 25, 17, 0)
        
        availability = service.create_weekly_availability(
            practitioner_id=sample_practitioner.id,
            day_of_week=0,  # Lundi
            start_time="09:00",
            end_time="17:00",
            effective_from=start_time.date()
        )
        
        assert availability is not None
        assert availability.practitioner_id == sample_practitioner.id
        assert availability.is_recurring == True
        assert availability.type == AvailabilityType.OPEN
    
    def test_create_availability_overlap_conflict(self, db_session, sample_practitioner):
        """Test RED: Détecter les conflits de chevauchement."""
        service = AvailabilityService(db_session)
        
        # Créer première disponibilité 9h-17h
        service.create_weekly_availability(
            practitioner_id=sample_practitioner.id,
            day_of_week=0,
            start_time="09:00", 
            end_time="17:00",
            effective_from=datetime(2025, 8, 25).date()
        )
        
        # Tenter de créer une disponibilité qui chevauche 14h-20h
        with pytest.raises(ValueError, match="Conflit de disponibilité"):
            service.create_weekly_availability(
                practitioner_id=sample_practitioner.id,
                day_of_week=0,
                start_time="14:00",
                end_time="20:00", 
                effective_from=datetime(2025, 8, 25).date()
            )
    
    def test_create_exception_availability(self, db_session, sample_practitioner):
        """Test RED: Créer une exception ponctuelle."""
        service = AvailabilityService(db_session)
        
        # Exception: fermé le 2025-08-29 (vendredi)
        exception_date = datetime(2025, 8, 29, 9, 0)
        
        availability = service.create_exception_availability(
            practitioner_id=sample_practitioner.id,
            start_datetime=exception_date,
            end_datetime=exception_date.replace(hour=17),
            availability_type=AvailabilityType.CLOSED,
            reason="Congé personnel"
        )
        
        assert availability is not None
        assert availability.type == AvailabilityType.CLOSED
        assert availability.is_recurring == False
    
    def test_get_effective_availability_for_date(self, db_session, sample_practitioner):
        """Test RED: Calculer la disponibilité effective pour une date."""
        service = AvailabilityService(db_session)
        
        # Disponibilité récurrente lundi 9h-17h
        service.create_weekly_availability(
            practitioner_id=sample_practitioner.id,
            day_of_week=0,
            start_time="09:00",
            end_time="17:00",
            effective_from=datetime(2025, 8, 25).date()
        )
        
        # Exception: fermé le lundi 2025-09-01
        service.create_exception_availability(
            practitioner_id=sample_practitioner.id,
            start_datetime=datetime(2025, 9, 1, 9, 0),
            end_datetime=datetime(2025, 9, 1, 17, 0),
            availability_type=AvailabilityType.CLOSED,
            reason="Férié"
        )
        
        # Test lundi normal (disponible)
        normal_monday = datetime(2025, 8, 25)
        availability = service.get_effective_availability_for_date(
            sample_practitioner.id, normal_monday.date()
        )
        assert len(availability) == 1
        assert availability[0].type == AvailabilityType.OPEN
        
        # Test lundi avec exception (fermé)
        exception_monday = datetime(2025, 9, 1)
        availability = service.get_effective_availability_for_date(
            sample_practitioner.id, exception_monday.date()
        )
        assert len(availability) == 1
        assert availability[0].type == AvailabilityType.CLOSED
    
    def test_update_weekly_availability(self, db_session, sample_practitioner):
        """Test RED: Modifier une disponibilité hebdomadaire."""
        service = AvailabilityService(db_session)
        
        # Créer disponibilité 9h-17h
        availability = service.create_weekly_availability(
            practitioner_id=sample_practitioner.id,
            day_of_week=0,
            start_time="09:00",
            end_time="17:00",
            effective_from=datetime(2025, 8, 25).date()
        )
        
        # Modifier en 8h-18h
        updated = service.update_weekly_availability(
            availability.id,
            start_time="08:00",
            end_time="18:00"
        )
        
        assert updated is not None
        # Vérifier que les heures sont mises à jour dans recurrence_pattern
        assert "08:00" in updated.recurrence_pattern
        assert "18:00" in updated.recurrence_pattern
    
    def test_delete_availability(self, db_session, sample_practitioner):
        """Test RED: Supprimer une disponibilité."""
        service = AvailabilityService(db_session)
        
        availability = service.create_weekly_availability(
            practitioner_id=sample_practitioner.id,
            day_of_week=0,
            start_time="09:00",
            end_time="17:00",
            effective_from=datetime(2025, 8, 25).date()
        )
        
        # Supprimer
        result = service.delete_availability(availability.id)
        assert result == True
        
        # Vérifier suppression
        deleted = db_session.query(Availability).filter(
            Availability.id == availability.id
        ).first()
        assert deleted is None
