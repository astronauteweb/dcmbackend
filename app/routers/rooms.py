from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from app.core.database import get_db
from app.models import Room, RoomType

router = APIRouter(tags=["rooms"])

# Schéma pour la création d'une room
class RoomCreate(BaseModel):
    name: str
    room_type: str  # "spa_bath_room" ou "massage_room"
    description: str | None = None
    capacity: int = 1
    is_active: bool = True

@router.get("/rooms", response_model=List[dict])
def get_rooms(db: Session = Depends(get_db)):
    """Récupère la liste des salles disponibles."""
    rooms = db.query(Room).all()
    return [
        {
            "id": room.id,
            "name": room.name,
            "description": room.description,
            "room_type": room.room_type.value if hasattr(room.room_type, 'value') else str(room.room_type),
            "capacity": room.capacity,
            "is_active": room.is_active
        }
        for room in rooms
    ]

@router.get("/rooms/{room_id}", response_model=dict)
def get_room_by_id(room_id: int, db: Session = Depends(get_db)):
    """Récupère une salle par son ID."""
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Salle non trouvée")
    
    return {
        "id": room.id,
        "name": room.name,
        "description": room.description,
        "room_type": room.room_type.value if hasattr(room.room_type, 'value') else str(room.room_type),
        "capacity": room.capacity,
        "is_active": room.is_active
    }

@router.post("/rooms", response_model=dict)
def create_room(room_data: RoomCreate, db: Session = Depends(get_db)):
    """Crée une nouvelle salle."""
    # Vérifier si une salle avec ce nom existe déjà
    existing_room = db.query(Room).filter(Room.name == room_data.name).first()
    if existing_room:
        raise HTTPException(status_code=400, detail="Une salle avec ce nom existe déjà")
    
    # Convertir le room_type string en enum
    try:
        room_type_enum = RoomType(room_data.room_type)
    except ValueError:
        raise HTTPException(
            status_code=400, 
            detail=f"Type de salle invalide. Valeurs acceptées: {[rt.value for rt in RoomType]}"
        )
    
    # Créer la nouvelle salle
    new_room = Room(
        name=room_data.name,
        room_type=room_type_enum,
        description=room_data.description,
        capacity=room_data.capacity,
        is_active=room_data.is_active
    )
    
    db.add(new_room)
    db.commit()
    db.refresh(new_room)
    
    return {
        "id": new_room.id,
        "name": new_room.name,
        "description": new_room.description,
        "room_type": new_room.room_type.value,
        "capacity": new_room.capacity,
        "is_active": new_room.is_active,
        "message": "Salle créée avec succès"
    }
