"""
🔧 TEST UNITAIRE SIMPLE DU SERVICE DE RÉSERVATION

Ce fichier contient des tests unitaires basiques pour le BookingService.
Pour un test complet du système, utilisez plutôt test_complex_scenario.py

📋 COMMENT LANCER CE TEST :
    pytest tests/test_booking_service.py

🎯 TEST PRINCIPAL RECOMMANDÉ :
    python test_complex_scenario.py (test de référence complet)
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, Practitioner, Service, Booking, BookingStatus, ServiceCategory
from app.booking_service import BookingService

# Configuration de la base de données de test en mémoire
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Fixture pour créer une base de données et une session propres pour chaque test."""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def sample_category(db_session):
    """Fixture pour une catégorie de test."""
    category = ServiceCategory(name="Test Category", slug="test-category", description="A category for testing")
    db_session.add(category)
    db_session.commit()
    return category


@pytest.fixture
def sample_service(db_session, sample_category):
    """Fixture pour un service de test."""
    service = Service(
        name="Test Service",
        duration_minutes=60,
        buffer_before_minutes=0,
        buffer_after_minutes=0,
        requires_practitioners=1,
        price=100,
        is_active=True,
        category_id=sample_category.id  # Lier le service à la catégorie
    )
    db_session.add(service)
    db_session.commit()
    return service


@pytest.fixture
def busy_practitioners(db_session, sample_service):
    """Fixture créant deux praticiens avec une charge de travail inégale."""
    # Praticien 1 (moins occupé)
    p1 = Practitioner(name="Practitioner Least Busy", email="p1@test.com", is_active=True)
    # Praticien 2 (plus occupé)
    p2 = Practitioner(name="Practitioner Most Busy", email="p2@test.com", is_active=True)

    db_session.add_all([p1, p2])
    db_session.commit()

    # Créer des réservations pour simuler la charge de travail
    # Le P2 a 2 réservations, le P1 en a 1.
    today = datetime.now().date()
    booking_time = datetime.combine(today, datetime.min.time())

    # 1 réservation pour P1
    booking1 = Booking(
        service_id=sample_service.id,
        start_datetime=booking_time + timedelta(hours=9),
        end_datetime=booking_time + timedelta(hours=10),
        status=BookingStatus.CONFIRMED,
        customer_name="Customer 1",
        customer_email="customer1@test.com",
        created_at=datetime.now()
    )
    booking1.practitioners.append(p1)

    # 2 réservations pour P2
    booking2 = Booking(
        service_id=sample_service.id,
        start_datetime=booking_time + timedelta(hours=11),
        end_datetime=booking_time + timedelta(hours=12),
        status=BookingStatus.CONFIRMED,
        customer_name="Customer 2",
        customer_email="customer2@test.com",
        created_at=datetime.now()
    )
    booking2.practitioners.append(p2)

    booking3 = Booking(
        service_id=sample_service.id,
        start_datetime=booking_time + timedelta(hours=14),
        end_datetime=booking_time + timedelta(hours=15),
        status=BookingStatus.CONFIRMED,
        customer_name="Customer 3",
        customer_email="customer3@test.com",
        created_at=datetime.now()
    )
    booking3.practitioners.append(p2)

    db_session.add_all([booking1, booking2, booking3])
    db_session.commit()

    return p1, p2


def test_assign_practitioners_chooses_least_busy(
    db_session,
    sample_service,
    busy_practitioners
):
    """
    Vérifie que la fonction d'assignation choisit bien le praticien le moins occupé.
    """
    practitioner_least_busy, practitioner_most_busy = busy_practitioners
    booking_service = BookingService(db_session)

    # Simuler la disponibilité des deux praticiens pour un nouveau créneau
    # (la disponibilité réelle est ici outrepassée car on teste l'assignation)
    new_booking_time = datetime.combine(datetime.now().date(), datetime.min.time()) + timedelta(hours=16)

    # Mock _is_practitioner_available pour qu'il retourne toujours True pour ce test
    # afin d'isoler la logique de sélection du moins occupé.
    original_is_available = booking_service._is_practitioner_available
    booking_service._is_practitioner_available = lambda pid, start, end: True

    # Appeler la fonction à tester
    assigned_ids = booking_service.assign_practitioners_for_booking(
        service_id=sample_service.id,
        start_time=new_booking_time,
        end_time=new_booking_time + timedelta(minutes=sample_service.duration_minutes)
    )

    # Restaurer la méthode originale
    booking_service._is_practitioner_available = original_is_available

    # Assertions
    assert assigned_ids is not None
    assert len(assigned_ids) == 1
    # L'ID assigné doit être celui du praticien le moins occupé (p1)
    assert assigned_ids[0] == practitioner_least_busy.id
    # Vérifier qu'il n'a pas choisi le plus occupé
    assert assigned_ids[0] != practitioner_most_busy.id
