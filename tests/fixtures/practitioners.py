"""
Fixtures pour les praticiens de test
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import Practitioner, Availability, AvailabilityType


@pytest.fixture
def sample_practitioner(db_session: Session) -> Practitioner:
    """Praticien de test standard"""
    practitioner = Practitioner(
        name="Marie Dubois",
        email="marie@douxcemoman.fr",
        is_active=True,
        calendar_color="#FF6B6B"
    )
    db_session.add(practitioner)
    db_session.commit()
    db_session.refresh(practitioner)
    return practitioner


@pytest.fixture
def second_practitioner(db_session: Session) -> Practitioner:
    """Deuxième praticien pour les services duo"""
    practitioner = Practitioner(
        name="Sophie Martin",
        email="sophie@douxcemoman.fr",
        is_active=True,
        calendar_color="#4ECDC4"
    )
    db_session.add(practitioner)
    db_session.commit()
    db_session.refresh(practitioner)
    return practitioner


@pytest.fixture
def practitioner_availability(db_session: Session, sample_practitioner: Practitioner):
    """Disponibilités de test pour un praticien"""
    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)
    
    # Créer des disponibilités pour demain
    morning_slot = Availability(
        practitioner_id=sample_practitioner.id,
        start_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=9)),
        end_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=12)),
        type=AvailabilityType.OPEN
    )
    
    afternoon_slot = Availability(
        practitioner_id=sample_practitioner.id,
        start_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=14)),
        end_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=17)),
        type=AvailabilityType.OPEN
    )
    
    db_session.add_all([morning_slot, afternoon_slot])
    db_session.commit()
    
    return [morning_slot, afternoon_slot]


@pytest.fixture
def duo_practitioners_availability(
    db_session: Session, 
    sample_practitioner: Practitioner,
    second_practitioner: Practitioner
):
    """Disponibilités synchronisées pour service duo"""
    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)
    
    availabilities = []
    
    for practitioner in [sample_practitioner, second_practitioner]:
        morning_slot = Availability(
            practitioner_id=practitioner.id,
            start_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=9)),
            end_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=12)),
            type=AvailabilityType.OPEN
        )
        
        afternoon_slot = Availability(
            practitioner_id=practitioner.id,
            start_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=14)),
            end_datetime=datetime.combine(tomorrow, datetime.min.time().replace(hour=17)),
            type=AvailabilityType.OPEN
        )
        
        availabilities.extend([morning_slot, afternoon_slot])
    
    db_session.add_all(availabilities)
    db_session.commit()
    
    return availabilities
