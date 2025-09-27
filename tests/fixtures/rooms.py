"""
Fixtures pour les salles de test
"""
import pytest
from sqlalchemy.orm import Session
from app.models import Room, RoomType


@pytest.fixture
def massage_room(db_session: Session) -> Room:
    """Salle de massage de test"""
    room = Room(
        name="Salle de massage 1",
        room_type=RoomType.MASSAGE_ROOM,
        capacity=2,
        is_active=True
    )
    db_session.add(room)
    db_session.commit()
    db_session.refresh(room)
    return room


@pytest.fixture
def spa_room(db_session: Session) -> Room:
    """Salle spa/bain de test"""
    room = Room(
        name="Salle d'eau",
        room_type=RoomType.SPA_BATH_ROOM,
        capacity=1,
        is_active=True
    )
    db_session.add(room)
    db_session.commit()
    db_session.refresh(room)
    return room


@pytest.fixture
def multiple_rooms(db_session: Session):
    """Plusieurs salles pour tests de contraintes"""
    rooms = [
        Room(
            name="Salle de massage 1",
            room_type=RoomType.MASSAGE_ROOM,
            capacity=2,
            is_active=True
        ),
        Room(
            name="Salle de massage 2", 
            room_type=RoomType.MASSAGE_ROOM,
            capacity=2,
            is_active=True
        ),
        Room(
            name="Salle d'eau",
            room_type=RoomType.SPA_BATH_ROOM,
            capacity=1,
            is_active=True
        )
    ]
    
    db_session.add_all(rooms)
    db_session.commit()
    
    for room in rooms:
        db_session.refresh(room)
    
    return rooms
