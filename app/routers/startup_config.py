"""
Router pour la gestion de la configuration de la période de démarrage
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime

from app.core.database import get_db
from app.services.buffer_service import BufferService
from app.models import Service


router = APIRouter(prefix="/api/startup", tags=["startup-config"])


class StartupConfigResponse(BaseModel):
    is_active: bool
    target_duration_minutes: int
    created_at: datetime = None
    updated_at: datetime = None


class StartupConfigUpdate(BaseModel):
    is_active: bool


class ServiceBufferInfo(BaseModel):
    service_id: int
    service_name: str
    base_duration_minutes: int
    startup_buffer_minutes: int
    effective_duration_minutes: int
    startup_period_active: bool


@router.get("/config", response_model=StartupConfigResponse)
def get_startup_config(db: Session = Depends(get_db)):
    """
    Récupère la configuration actuelle de la période de démarrage
    """
    buffer_service = BufferService(db)
    config = buffer_service._get_startup_config()
    
    if config:
        return StartupConfigResponse(
            is_active=config.is_active,
            target_duration_minutes=config.target_duration_minutes,
            created_at=config.created_at,
            updated_at=config.updated_at
        )
    else:
        # Configuration par défaut
        return StartupConfigResponse(
            is_active=True,
            target_duration_minutes=120
        )


@router.put("/config", response_model=StartupConfigResponse)
def update_startup_config(
    config_update: StartupConfigUpdate,
    db: Session = Depends(get_db)
):
    """
    Met à jour la configuration de la période de démarrage
    """
    buffer_service = BufferService(db)
    buffer_service.set_startup_period_active(config_update.is_active)
    
    # Récupérer la configuration mise à jour
    updated_config = buffer_service._get_startup_config()
    
    return StartupConfigResponse(
        is_active=updated_config.is_active,
        target_duration_minutes=updated_config.target_duration_minutes,
        created_at=updated_config.created_at,
        updated_at=updated_config.updated_at
    )


@router.get("/services/buffers")
def get_all_services_buffer_info(db: Session = Depends(get_db)):
    """
    Récupère les informations de buffer pour tous les services
    """
    buffer_service = BufferService(db)
    
    # Récupérer tous les services actifs
    services = db.query(Service).filter(Service.is_active == True).all()
    
    services_info = []
    for service in services:
        buffer_breakdown = buffer_service.get_buffer_breakdown(service)
        services_info.append(ServiceBufferInfo(
            service_id=service.id,
            service_name=buffer_breakdown["service_name"],
            base_duration_minutes=buffer_breakdown["base_duration_minutes"],
            startup_buffer_minutes=buffer_breakdown["startup_buffer_minutes"],
            effective_duration_minutes=buffer_breakdown["effective_duration_minutes"],
            startup_period_active=buffer_breakdown["startup_period_active"]
        ))
    
    return {
        "services": services_info,
        "startup_period_active": buffer_service.is_startup_period_active(),
        "target_duration_minutes": buffer_service.STARTUP_TARGET_DURATION_MINUTES
    }


@router.get("/services/{service_id}/buffer")
def get_service_buffer_info(service_id: int, db: Session = Depends(get_db)):
    """
    Récupère les informations de buffer pour un service spécifique
    """
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service non trouvé")
    
    buffer_service = BufferService(db)
    buffer_breakdown = buffer_service.get_buffer_breakdown(service)
    
    return ServiceBufferInfo(
        service_id=service.id,
        service_name=buffer_breakdown["service_name"],
        base_duration_minutes=buffer_breakdown["base_duration_minutes"],
        startup_buffer_minutes=buffer_breakdown["startup_buffer_minutes"],
        effective_duration_minutes=buffer_breakdown["effective_duration_minutes"],
        startup_period_active=buffer_breakdown["startup_period_active"]
    )
