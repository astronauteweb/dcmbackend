from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Dict, Any
import sys
import os

from app.core.database import get_db
from app.models import ServiceCategory, Service, Practitioner, Room, StartupPeriodConfig
from app.models import PractitionerUser, AuthSession, AuditLog
from app.services.auth_service import AuthService

# Import du script de population
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

router = APIRouter(prefix="/admin", tags=["administration"])
auth_service = AuthService()

class PopulationResponse(BaseModel):
    success: bool
    message: str
    data: Dict[str, Any]

@router.post("/populate-database", response_model=PopulationResponse)
def populate_production_database(db: Session = Depends(get_db)):
    """
    Endpoint d'administration pour populer la base de données de production.
    ⚠️ ATTENTION: Cet endpoint ne doit être utilisé qu'une seule fois lors du déploiement initial.
    """
    try:
        # Import du module de population
        from populate_production_data import (
            create_service_categories, create_services, create_practitioners,
            create_rooms, create_startup_config
        )

        print("🚀 Début de la population via endpoint admin...")

        # Vérifier si des données existent déjà
        existing_categories = db.query(ServiceCategory).count()
        existing_services = db.query(Service).count()
        existing_practitioners = db.query(Practitioner).count()

        if existing_categories > 0 or existing_services > 0 or existing_practitioners > 0:
            return PopulationResponse(
                success=False,
                message="La base de données contient déjà des données. Population annulée pour éviter les doublons.",
                data={
                    "existing_categories": existing_categories,
                    "existing_services": existing_services,
                    "existing_practitioners": existing_practitioners
                }
            )

        # 1. Créer les catégories
        categories = create_service_categories(db)

        # 2. Créer les services
        services = create_services(db, categories)

        # 3. Créer les praticiens
        practitioners = create_practitioners(db)

        # 4. Créer les salles
        rooms = create_rooms(db)

        # 5. Créer la configuration
        startup_config = create_startup_config(db)

        # Valider toutes les modifications
        db.commit()

        return PopulationResponse(
            success=True,
            message="Base de données populée avec succès!",
            data={
                "categories_created": len(categories),
                "services_created": len(services),
                "practitioners_created": len(practitioners),
                "rooms_created": len(rooms),
                "startup_config_created": 1
            }
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la population de la base de données: {str(e)}"
        )

@router.get("/database-status")
def get_database_status(db: Session = Depends(get_db)):
    """
    Vérifier l'état actuel de la base de données.
    """
    try:
        status = {
            "categories": db.query(ServiceCategory).count(),
            "services": db.query(Service).count(),
            "practitioners": db.query(Practitioner).count(),
            "rooms": db.query(Room).count(),
            "startup_configs": db.query(StartupPeriodConfig).count()
        }
        
        return {
            "success": True,
            "message": "État de la base de données récupéré",
            "data": status,
            "is_empty": all(count == 0 for count in status.values())
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la vérification: {str(e)}"
        )

@router.delete("/reset-reference-data")
def reset_reference_data(confirm: bool = False, db: Session = Depends(get_db)):
    """
    ⚠️ DANGER: Supprime toutes les données de référence (sauf bookings et disponibilités).
    Nécessite confirmation explicite.
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation requise. Ajoutez ?confirm=true pour confirmer la suppression."
        )
    
    try:
        # Supprimer dans l'ordre inverse des dépendances
        deleted_services = db.query(Service).delete()
        deleted_categories = db.query(ServiceCategory).delete()
        deleted_practitioners = db.query(Practitioner).delete()
        deleted_rooms = db.query(Room).delete()
        deleted_configs = db.query(StartupPeriodConfig).delete()
        
        db.commit()
        
        return {
            "success": True,
            "message": "Données de référence supprimées avec succès",
            "data": {
                "services_deleted": deleted_services,
                "categories_deleted": deleted_categories,
                "practitioners_deleted": deleted_practitioners,
                "rooms_deleted": deleted_rooms,
                "configs_deleted": deleted_configs
            }
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la suppression: {str(e)}"
        )


@router.delete("/auth/clear-users")
def clear_practitioner_users(confirm: bool = False, db: Session = Depends(get_db)):
    """
    ⚠️ DANGER: Supprime tous les comptes back-office praticiens et leurs dépendances.
    Ordre: auth_sessions -> audit_logs -> practitioner_users
    Nécessite `?confirm=true`.
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation requise. Ajoutez ?confirm=true pour confirmer la suppression."
        )

    try:
        # Supprimer les dépendances d'abord
        deleted_sessions = db.query(AuthSession).delete()
        deleted_audits = db.query(AuditLog).delete()
        deleted_users = db.query(PractitionerUser).delete()

        db.commit()

        return {
            "success": True,
            "message": "Comptes back-office et dépendances supprimés avec succès",
            "data": {
                "auth_sessions_deleted": deleted_sessions,
                "audit_logs_deleted": deleted_audits,
                "practitioner_users_deleted": deleted_users,
            }
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la suppression des comptes back-office: {str(e)}"
        )
