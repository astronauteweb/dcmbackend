from datetime import datetime, date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from app.core.database import get_db
from app.models import Practitioner, Availability, AvailabilityType
from app.availability_service import AvailabilityService

router = APIRouter(prefix="/availability", tags=["availability"])

# Schemas Pydantic simplifiés
class TimeSlot(BaseModel):
    start: str = Field(..., pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$", description="Heure de début (HH:MM)")
    end: str = Field(..., pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$", description="Heure de fin (HH:MM)")

class CreateDailyAvailabilityRequest(BaseModel):
    practitioner_id: int = Field(..., description="ID du praticien")
    date: str = Field(..., description="Date au format YYYY-MM-DD")
    time_slots: List[TimeSlot] = Field(..., description="Liste des créneaux horaires")

class AvailabilityResponse(BaseModel):
    id: int
    practitioner_id: int
    start_datetime: str
    end_datetime: str
    type: str

@router.post("/daily", response_model=List[AvailabilityResponse])
def create_daily_availability(
    request: CreateDailyAvailabilityRequest,
    db: Session = Depends(get_db)
):
    """
    Crée des disponibilités ponctuelles pour une journée.
    Exemple: {"practitioner_id": 1, "date": "2024-09-04", "time_slots": [{"start": "11:00", "end": "13:00"}, {"start": "15:00", "end": "18:00"}]}
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == request.practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    try:
        # Parse la date
        target_date = datetime.fromisoformat(request.date).date()
        
        # Convertir les time_slots au format attendu
        time_slots_dict = [{"start": slot.start, "end": slot.end} for slot in request.time_slots]
        
        # Créer les disponibilités
        service = AvailabilityService(db)
        availabilities = service.create_daily_availability(
            practitioner_id=request.practitioner_id,
            target_date=target_date,
            time_slots=time_slots_dict
        )
        
        return [
            AvailabilityResponse(
                id=avail.id,
                practitioner_id=avail.practitioner_id,
                start_datetime=avail.start_datetime.isoformat(),
                end_datetime=avail.end_datetime.isoformat(),
                type=avail.type.value
            )
            for avail in availabilities
        ]
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la création: {str(e)}")

@router.get("/{practitioner_id}", response_model=List[AvailabilityResponse])
def get_availability_for_date(
    practitioner_id: int = Path(..., description="ID du praticien"),
    date: str = Query(..., description="Date au format YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    """
    Récupère les disponibilités d'un praticien pour une date donnée.
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    try:
        # Parse la date
        target_date = datetime.fromisoformat(date).date()
        
        # Récupérer les disponibilités
        service = AvailabilityService(db)
        availabilities = service.get_effective_availability_for_date(practitioner_id, target_date)
        
        return [
            AvailabilityResponse(
                id=avail.id,
                practitioner_id=avail.practitioner_id,
                start_datetime=avail.start_datetime.isoformat(),
                end_datetime=avail.end_datetime.isoformat(),
                type=avail.type.value
            )
            for avail in availabilities
        ]
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Format de date invalide: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération: {str(e)}")

@router.delete("/{availability_id}")
def delete_availability(
    availability_id: int = Path(..., description="ID de la disponibilité"),
    db: Session = Depends(get_db)
):
    """
    Supprime une disponibilité.
    """
    try:
        service = AvailabilityService(db)
        success = service.delete_availability(availability_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Disponibilité non trouvée")
        
        return {"message": "Disponibilité supprimée avec succès"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la suppression: {str(e)}")

@router.get("/practitioner/{practitioner_id}/all", response_model=List[AvailabilityResponse])
def get_all_availabilities(
    practitioner_id: int = Path(..., description="ID du praticien"),
    db: Session = Depends(get_db)
):
    """
    Récupère toutes les disponibilités d'un praticien.
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    # Récupérer toutes les disponibilités
    availabilities = db.query(Availability).filter(
        Availability.practitioner_id == practitioner_id
    ).order_by(Availability.start_datetime).all()
    
    return [
        AvailabilityResponse(
            id=avail.id,
            practitioner_id=avail.practitioner_id,
            start_datetime=avail.start_datetime.isoformat(),
            end_datetime=avail.end_datetime.isoformat(),
            type=avail.type.value
        )
        for avail in availabilities
    ]
