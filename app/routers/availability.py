from datetime import datetime, date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from app.db import SessionLocal
from app.models import Practitioner, Availability, AvailabilityType
from app.availability_service import AvailabilityService

router = APIRouter(prefix="/api/practitioners", tags=["availability"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Schemas Pydantic
class CreateWeeklyAvailabilityRequest(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6, description="0=Lundi, 6=Dimanche")
    start_time: str = Field(..., pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$", description="Format HH:MM")
    end_time: str = Field(..., pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$", description="Format HH:MM")
    effective_from: str = Field(..., description="Date de début au format YYYY-MM-DD")

class CreateExceptionRequest(BaseModel):
    start_datetime: str = Field(..., description="Début au format ISO")
    end_datetime: str = Field(..., description="Fin au format ISO")
    availability_type: str = Field(..., description="OPEN ou CLOSED")
    reason: Optional[str] = Field(None, description="Raison de l'exception")

class UpdateWeeklyAvailabilityRequest(BaseModel):
    start_time: Optional[str] = Field(None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    end_time: Optional[str] = Field(None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")

class AvailabilityResponse(BaseModel):
    id: int
    practitioner_id: int
    start_datetime: str
    end_datetime: str
    type: str
    is_recurring: bool
    recurrence_pattern: Optional[str]

@router.post("/{practitioner_id}/availability/weekly", response_model=AvailabilityResponse)
def create_weekly_availability(
    practitioner_id: int = Path(..., description="ID du praticien"),
    request: CreateWeeklyAvailabilityRequest = ...,
    db: Session = Depends(get_db)
):
    """
    Crée une disponibilité récurrente hebdomadaire pour un praticien.
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    try:
        # Parse la date effective_from
        effective_from = datetime.fromisoformat(request.effective_from).date()
        
        # Créer la disponibilité
        service = AvailabilityService(db)
        availability = service.create_weekly_availability(
            practitioner_id=practitioner_id,
            day_of_week=request.day_of_week,
            start_time=request.start_time,
            end_time=request.end_time,
            effective_from=effective_from
        )
        
        return AvailabilityResponse(
            id=availability.id,
            practitioner_id=availability.practitioner_id,
            start_datetime=availability.start_datetime.isoformat(),
            end_datetime=availability.end_datetime.isoformat(),
            type=availability.type.value,
            is_recurring=availability.is_recurring,
            recurrence_pattern=availability.recurrence_pattern
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la création: {str(e)}")

@router.post("/{practitioner_id}/availability/exception", response_model=AvailabilityResponse)
def create_exception_availability(
    practitioner_id: int = Path(..., description="ID du praticien"),
    request: CreateExceptionRequest = ...,
    db: Session = Depends(get_db)
):
    """
    Crée une exception ponctuelle (fermeture ou ouverture exceptionnelle).
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    try:
        # Parse les datetimes
        start_datetime = datetime.fromisoformat(request.start_datetime.replace('Z', '+00:00'))
        end_datetime = datetime.fromisoformat(request.end_datetime.replace('Z', '+00:00'))
        
        # Valider le type
        if request.availability_type not in ["OPEN", "CLOSED"]:
            raise ValueError("availability_type doit être OPEN ou CLOSED")
        
        availability_type = AvailabilityType.OPEN if request.availability_type == "OPEN" else AvailabilityType.CLOSED
        
        # Créer l'exception
        service = AvailabilityService(db)
        availability = service.create_exception_availability(
            practitioner_id=practitioner_id,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            availability_type=availability_type,
            reason=request.reason
        )
        
        return AvailabilityResponse(
            id=availability.id,
            practitioner_id=availability.practitioner_id,
            start_datetime=availability.start_datetime.isoformat(),
            end_datetime=availability.end_datetime.isoformat(),
            type=availability.type.value,
            is_recurring=availability.is_recurring,
            recurrence_pattern=availability.recurrence_pattern
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la création: {str(e)}")

@router.get("/{practitioner_id}/availability", response_model=List[AvailabilityResponse])
def get_availability_for_date(
    practitioner_id: int = Path(..., description="ID du praticien"),
    date: str = Query(..., description="Date au format YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    """
    Récupère la disponibilité effective d'un praticien pour une date donnée.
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
                id=avail.id if hasattr(avail, 'id') and avail.id else 0,
                practitioner_id=avail.practitioner_id,
                start_datetime=avail.start_datetime.isoformat(),
                end_datetime=avail.end_datetime.isoformat(),
                type=avail.type.value,
                is_recurring=avail.is_recurring,
                recurrence_pattern=avail.recurrence_pattern
            )
            for avail in availabilities
        ]
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Format de date invalide: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération: {str(e)}")

@router.get("/{practitioner_id}/availability/all")
def get_all_availabilities(
    practitioner_id: int = Path(..., description="ID du praticien"),
    db: Session = Depends(get_db)
):
    """
    Récupère toutes les disponibilités configurées pour un praticien.
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    # Récupérer toutes les disponibilités
    availabilities = db.query(Availability).filter(
        Availability.practitioner_id == practitioner_id
    ).all()
    
    return [
        AvailabilityResponse(
            id=avail.id,
            practitioner_id=avail.practitioner_id,
            start_datetime=avail.start_datetime.isoformat(),
            end_datetime=avail.end_datetime.isoformat(),
            type=avail.type.value,
            is_recurring=avail.is_recurring,
            recurrence_pattern=avail.recurrence_pattern
        )
        for avail in availabilities
    ]

@router.put("/{practitioner_id}/availability/{availability_id}", response_model=AvailabilityResponse)
def update_weekly_availability(
    practitioner_id: int = Path(..., description="ID du praticien"),
    availability_id: int = Path(..., description="ID de la disponibilité"),
    request: UpdateWeeklyAvailabilityRequest = ...,
    db: Session = Depends(get_db)
):
    """
    Met à jour une disponibilité récurrente.
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    try:
        service = AvailabilityService(db)
        availability = service.update_weekly_availability(
            availability_id=availability_id,
            start_time=request.start_time,
            end_time=request.end_time
        )
        
        if not availability:
            raise HTTPException(status_code=404, detail="Disponibilité non trouvée")
        
        return AvailabilityResponse(
            id=availability.id,
            practitioner_id=availability.practitioner_id,
            start_datetime=availability.start_datetime.isoformat(),
            end_datetime=availability.end_datetime.isoformat(),
            type=availability.type.value,
            is_recurring=availability.is_recurring,
            recurrence_pattern=availability.recurrence_pattern
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la mise à jour: {str(e)}")

@router.delete("/{practitioner_id}/availability/{availability_id}")
def delete_availability(
    practitioner_id: int = Path(..., description="ID du praticien"),
    availability_id: int = Path(..., description="ID de la disponibilité"),
    db: Session = Depends(get_db)
):
    """
    Supprime une disponibilité.
    """
    # Vérifier que le praticien existe
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    try:
        service = AvailabilityService(db)
        success = service.delete_availability(availability_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Disponibilité non trouvée")
        
        return {"message": "Disponibilité supprimée avec succès"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la suppression: {str(e)}")

@router.get("/{practitioner_id}")
def get_practitioner_info(
    practitioner_id: int = Path(..., description="ID du praticien"),
    db: Session = Depends(get_db)
):
    """
    Récupère les informations d'un praticien.
    """
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Praticien non trouvé")
    
    return {
        "id": practitioner.id,
        "name": practitioner.name,
        "email": practitioner.email,
        "is_active": practitioner.is_active,
        "calendar_color": practitioner.calendar_color
    }
