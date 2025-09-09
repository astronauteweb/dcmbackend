from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models import Room

router = APIRouter(prefix="/api", tags=["rooms"])

@router.get("/rooms", response_model=List[dict])
def get_rooms(db: Session = Depends(get_db)):
    """Récupère la liste des salles disponibles."""
    rooms = db.query(Room).all()
    return [
        {
            "id": room.id,
            "name": room.name,
            "description": room.description,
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
        "capacity": room.capacity,
        "is_active": room.is_active
    }
