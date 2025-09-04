"""
Tests pour les contraintes de salles - Approche TDD
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.models import Base, Room, Service, ServiceCategory, Booking, RoomType
from app.services.room_service import RoomService
from app.services.booking_service import BookingService


@pytest.fixture
def db_session():
    """Fixture pour une session de base de données de test"""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def setup_rooms(db_session: Session):
    """Setup des salles de test"""
    # Salle 1: Spa bébé et Bain enveloppé (exclusifs)
    room1 = Room(
        name="Salle Aquatique",
        room_type=RoomType.SPA_BATH_ROOM,
        capacity=1,
        is_active=True
    )
    
    # Salle 2: Table de massage
    room2 = Room(
        name="Salle Massage",
        room_type=RoomType.MASSAGE_ROOM,
        capacity=1,
        is_active=True
    )
    
    db_session.add_all([room1, room2])
    db_session.commit()
    
    return {"spa_bath_room": room1, "massage_room": room2}


@pytest.fixture
def setup_services(db_session: Session):
    """Setup des services de test"""
    # Catégorie bébé
    baby_category = ServiceCategory(
        name="Pour Bébé",
        slug="bebe",
        is_active=True
    )
    
    # Catégorie maman
    mom_category = ServiceCategory(
        name="Pour Maman",
        slug="maman",
        is_active=True
    )
    
    db_session.add_all([baby_category, mom_category])
    db_session.flush()
    
    # Services
    spa_baby = Service(
        category_id=baby_category.id,
        name="Spa Bébé",
        duration_minutes=45,
        requires_practitioners=1,
        room_type_required=RoomType.SPA_BATH_ROOM,
        is_active=True
    )
    
    wrapped_bath = Service(
        category_id=baby_category.id,
        name="Bain Enveloppé",
        duration_minutes=30,
        requires_practitioners=1,
        room_type_required=RoomType.SPA_BATH_ROOM,
        is_active=True
    )
    
    prenatal_massage = Service(
        category_id=mom_category.id,
        name="Massage Prénatal",
        duration_minutes=60,
        requires_practitioners=1,
        room_type_required=RoomType.MASSAGE_ROOM,
        is_active=True
    )
    
    db_session.add_all([spa_baby, wrapped_bath, prenatal_massage])
    db_session.commit()
    
    return {
        "spa_baby": spa_baby,
        "wrapped_bath": wrapped_bath,
        "prenatal_massage": prenatal_massage
    }


class TestRoomConstraints:
    """Tests pour les contraintes de salles"""
    
    def test_spa_baby_and_wrapped_bath_are_exclusive(self, db_session, setup_rooms, setup_services):
        """Test: Spa bébé et Bain enveloppé ne peuvent pas être sur le même créneau"""
        rooms = setup_rooms
        services = setup_services
        room_service = RoomService(db_session)
        
        # Créer une réservation Spa bébé
        start_time = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(minutes=45)
        
        spa_booking = Booking(
            service_id=services["spa_baby"].id,
            start_datetime=start_time,
            end_datetime=end_time,
            customer_name="Test Client",
            customer_email="test@example.com",
            created_at=datetime.now()
        )
        db_session.add(spa_booking)
        db_session.commit()
        
        # Tenter de réserver un Bain enveloppé sur le même créneau
        wrapped_start = start_time + timedelta(minutes=10)  # Chevauchement
        wrapped_end = wrapped_start + timedelta(minutes=30)
        
        is_available = room_service.is_room_available_for_service(
            service=services["wrapped_bath"],
            start_datetime=wrapped_start,
            end_datetime=wrapped_end
        )
        
        assert not is_available, "Bain enveloppé ne devrait pas être disponible quand Spa bébé est réservé"
    
    def test_massage_room_single_occupancy(self, db_session, setup_rooms, setup_services):
        """Test: Salle de massage ne peut avoir qu'un seul massage à la fois"""
        rooms = setup_rooms
        services = setup_services
        room_service = RoomService(db_session)
        
        # Créer une réservation massage
        start_time = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(minutes=60)
        
        massage_booking = Booking(
            service_id=services["prenatal_massage"].id,
            start_datetime=start_time,
            end_datetime=end_time,
            customer_name="Test Client",
            customer_email="test@example.com",
            created_at=datetime.now()
        )
        db_session.add(massage_booking)
        db_session.commit()
        
        # Tenter de réserver un autre massage sur le même créneau
        overlapping_start = start_time + timedelta(minutes=30)  # Chevauchement
        overlapping_end = overlapping_start + timedelta(minutes=60)
        
        is_available = room_service.is_room_available_for_service(
            service=services["prenatal_massage"],
            start_datetime=overlapping_start,
            end_datetime=overlapping_end
        )
        
        assert not is_available, "Salle de massage ne devrait pas être disponible pour un second massage"
    
    def test_different_room_types_can_be_simultaneous(self, db_session, setup_rooms, setup_services):
        """Test: Services de salles différentes peuvent être simultanés"""
        rooms = setup_rooms
        services = setup_services
        room_service = RoomService(db_session)
        
        # Créer une réservation Spa bébé
        start_time = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        spa_end = start_time + timedelta(minutes=45)
        
        spa_booking = Booking(
            service_id=services["spa_baby"].id,
            start_datetime=start_time,
            end_datetime=spa_end,
            customer_name="Test Client 1",
            customer_email="test1@example.com",
            created_at=datetime.now()
        )
        db_session.add(spa_booking)
        db_session.commit()
        
        # Vérifier qu'un massage peut être réservé simultanément
        massage_start = start_time + timedelta(minutes=15)  # Chevauchement temporel
        massage_end = massage_start + timedelta(minutes=60)
        
        is_available = room_service.is_room_available_for_service(
            service=services["prenatal_massage"],
            start_datetime=massage_start,
            end_datetime=massage_end
        )
        
        assert is_available, "Massage devrait être disponible simultanément au Spa bébé (salles différentes)"
    
    def test_sequential_bookings_same_room_are_allowed(self, db_session, setup_rooms, setup_services):
        """Test: Réservations séquentielles dans la même salle sont autorisées"""
        rooms = setup_rooms
        services = setup_services
        room_service = RoomService(db_session)
        
        # Créer une réservation Spa bébé
        start_time = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        spa_end = start_time + timedelta(minutes=45)
        
        spa_booking = Booking(
            service_id=services["spa_baby"].id,
            start_datetime=start_time,
            end_datetime=spa_end,
            customer_name="Test Client 1",
            customer_email="test1@example.com",
            created_at=datetime.now()
        )
        db_session.add(spa_booking)
        db_session.commit()
        
        # Vérifier qu'un Bain enveloppé peut être réservé juste après
        wrapped_start = spa_end  # Commence exactement quand le spa finit
        wrapped_end = wrapped_start + timedelta(minutes=30)
        
        is_available = room_service.is_room_available_for_service(
            service=services["wrapped_bath"],
            start_datetime=wrapped_start,
            end_datetime=wrapped_end
        )
        
        assert is_available, "Bain enveloppé devrait être disponible après le Spa bébé"
    
    def test_get_available_rooms_for_service(self, db_session, setup_rooms, setup_services):
        """Test: Récupération des salles disponibles pour un service"""
        rooms = setup_rooms
        services = setup_services
        room_service = RoomService(db_session)
        
        start_time = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(minutes=45)
        
        # Vérifier les salles disponibles pour Spa bébé
        available_rooms = room_service.get_available_rooms_for_service(
            service=services["spa_baby"],
            start_datetime=start_time,
            end_datetime=end_time
        )
        
        assert len(available_rooms) == 1
        assert available_rooms[0].room_type == RoomType.SPA_BATH_ROOM
        
        # Vérifier les salles disponibles pour massage
        available_rooms_massage = room_service.get_available_rooms_for_service(
            service=services["prenatal_massage"],
            start_datetime=start_time,
            end_datetime=end_time
        )
        
        assert len(available_rooms_massage) == 1
        assert available_rooms_massage[0].room_type == RoomType.MASSAGE_ROOM
