"""
Fixtures pour les services et prestations de test
"""
import pytest
from sqlalchemy.orm import Session
from app.models import Service, ServiceCategory, RoomType


@pytest.fixture
def sample_service_category(db_session: Session) -> ServiceCategory:
    """Catégorie de service de test"""
    category = ServiceCategory(
        name="Massages",
        slug="massages",
        description="Massages bien-être",
        display_order=1,
        is_active=True
    )
    db_session.add(category)
    db_session.commit()
    db_session.refresh(category)
    return category


@pytest.fixture
def sample_service(db_session: Session, sample_service_category: ServiceCategory) -> Service:
    """Service de test standard"""
    service = Service(
        name="Massage relaxant",
        description="Massage de détente de 60 minutes",
        duration_minutes=60,
        price=8500,  # 85€
        requires_practitioners=1,
        buffer_before_minutes=0,
        buffer_after_minutes=30,
        room_type_required=RoomType.MASSAGE_ROOM,
        category_id=sample_service_category.id,
        is_active=True
    )
    db_session.add(service)
    db_session.commit()
    db_session.refresh(service)
    return service


@pytest.fixture
def duo_service(db_session: Session, sample_service_category: ServiceCategory) -> Service:
    """Service duo de test"""
    service = Service(
        name="Massage prénatal duo",
        description="Massage prénatal avec 2 praticiens",
        duration_minutes=60,
        price=12000,  # 120€
        requires_practitioners=2,
        buffer_before_minutes=0,
        buffer_after_minutes=60,
        room_type_required=RoomType.MASSAGE_ROOM,
        category_id=sample_service_category.id,
        is_active=True
    )
    db_session.add(service)
    db_session.commit()
    db_session.refresh(service)
    return service


@pytest.fixture
def spa_service(db_session: Session, sample_service_category: ServiceCategory) -> Service:
    """Service spa nécessitant salle d'eau"""
    service = Service(
        name="Spa bébé",
        description="Bain relaxant pour bébé",
        duration_minutes=45,
        price=6500,  # 65€
        requires_practitioners=1,
        buffer_before_minutes=15,
        buffer_after_minutes=45,
        room_type_required=RoomType.SPA_BATH_ROOM,
        category_id=sample_service_category.id,
        is_active=True
    )
    db_session.add(service)
    db_session.commit()
    db_session.refresh(service)
    return service
