from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Dict, Any
import sys
import os

from app.core.database import get_db
from app.models import ServiceCategory, Service, Practitioner, Room, StartupPeriodConfig, Availability, TimeOff, booking_practitioners
from app.models import PractitionerUser, AuthSession, AuditLog
from datetime import datetime
from app.services.auth_service import AuthService

# Import du script de population
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

router = APIRouter(prefix="/admin", tags=["administration"])
auth_service = AuthService()

class PopulationResponse(BaseModel):
    success: bool
    message: str
    data: Dict[str, Any]


class PromoteAdminRequest(BaseModel):
    email: EmailStr | None = None
    practitioner_id: int | None = None

    def validate_input(self):
        if not self.email and not self.practitioner_id:
            raise HTTPException(status_code=400, detail="Provide either 'email' or 'practitioner_id'")

@router.post("/auth/promote-admin")
def promote_admin(payload: PromoteAdminRequest, db: Session = Depends(get_db)):
    """
    Promouvoir un compte praticien en administrateur (`is_admin=True`).
    Paramètres:
      - email (optionnel)
      - practitioner_id (optionnel)
    L'un des deux est requis.
    """
    from app.models import PractitionerUser

    payload.validate_input()

    user = None
    if payload.email:
        user = db.query(PractitionerUser).filter(PractitionerUser.email == payload.email).first()
    elif payload.practitioner_id:
        user = db.query(PractitionerUser).filter(PractitionerUser.practitioner_id == payload.practitioner_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.is_active:
        raise HTTPException(status_code=400, detail="User is not active")

    if user.is_admin:
        return {"success": True, "message": "User is already admin", "data": {"user_id": user.id, "email": user.email, "is_admin": True}}

    user.is_admin = True
    db.commit()
    db.refresh(user)
    return {"success": True, "message": "User promoted to admin", "data": {"user_id": user.id, "email": user.email, "is_admin": user.is_admin}}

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

@router.delete("/practitioners/{practitioner_id}", status_code=status.HTTP_200_OK)
def delete_practitioner(
    practitioner_id: int,
    db: Session = Depends(get_db)
):
    """
    Supprime (soft delete) un praticien, son compte utilisateur et ses disponibilités futures.
    """
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Practitioner not found")

    try:
        # 1. Marquer le praticien comme inactif
        practitioner.is_active = False

        # 2. Désactiver le compte utilisateur associé
        if practitioner.user_account:
            practitioner.user_account.is_active = False

        # 3. Supprimer les disponibilités futures
        db.query(Availability).filter(
            Availability.practitioner_id == practitioner_id,
            Availability.start_datetime >= datetime.utcnow()
        ).delete(synchronize_session=False)

        db.commit()

        return {"message": f"Practitioner {practitioner.name} has been deactivated and future availabilities cleared."}

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred: {str(e)}"
        )

@router.delete("/practitioners/{practitioner_id}/force", status_code=status.HTTP_200_OK)
def hard_delete_practitioner(
    practitioner_id: int,
    db: Session = Depends(get_db)
):
    """
    DANGER: Supprime définitivement un praticien et toutes ses données associées.
    Cette action est irréversible et peut corrompre l'historique des réservations.
    """
    practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
    if not practitioner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Practitioner not found")

    try:
        # 1. Supprimer le compte utilisateur et ses dépendances (cascade)
        if practitioner.user_account:
            db.delete(practitioner.user_account)

        # 2. Supprimer les disponibilités et congés
        db.query(Availability).filter(Availability.practitioner_id == practitioner_id).delete(synchronize_session=False)
        db.query(TimeOff).filter(TimeOff.practitioner_id == practitioner_id).delete(synchronize_session=False)

        # 3. Supprimer les associations avec les réservations
        db.execute(booking_practitioners.delete().where(booking_practitioners.c.practitioner_id == practitioner_id))

        # 4. Supprimer le praticien
        db.delete(practitioner)

        db.commit()

        return {"message": f"Practitioner {practitioner.name} and all associated data have been permanently deleted."}

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during hard delete: {str(e)}"
        )

@router.delete("/clear-all-availabilities")
def clear_all_availabilities(confirm: bool = False, db: Session = Depends(get_db)):
    """
    ⚠️ DANGER: Supprime toutes les disponibilités de tous les praticiens.
    Nécessite confirmation explicite avec ?confirm=true.
    Utile pour nettoyer les résidus de test.
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation requise. Ajoutez ?confirm=true pour confirmer la suppression."
        )
    
    try:
        # Compter les disponibilités avant suppression
        total_availabilities = db.query(Availability).count()
        
        # Supprimer toutes les disponibilités
        deleted_count = db.query(Availability).delete()
        
        db.commit()
        
        return {
            "success": True,
            "message": "Toutes les disponibilités ont été supprimées avec succès",
            "data": {
                "total_availabilities_found": total_availabilities,
                "availabilities_deleted": deleted_count
            }
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la suppression des disponibilités: {str(e)}"
        )

@router.get("/services/duplicates")
def find_duplicate_services(db: Session = Depends(get_db)):
    """
    Trouve les services en double (même nom dans la même catégorie).
    """
    try:
        from sqlalchemy import func
        
        # Trouver les services avec le même nom dans la même catégorie
        duplicates_query = db.query(
            Service.name,
            Service.category_id,
            func.count(Service.id).label('count')
        ).group_by(
            Service.name, 
            Service.category_id
        ).having(
            func.count(Service.id) > 1
        ).all()
        
        duplicate_details = []
        for duplicate in duplicates_query:
            services = db.query(Service).filter(
                Service.name == duplicate.name,
                Service.category_id == duplicate.category_id
            ).all()
            
            duplicate_details.append({
                "service_name": duplicate.name,
                "category_id": duplicate.category_id,
                "count": duplicate.count,
                "services": [
                    {
                        "id": s.id,
                        "name": s.name,
                        "requires_practitioners": s.requires_practitioners,
                        "duration_minutes": s.duration_minutes,
                        "price": s.price
                    } for s in services
                ]
            })
        
        return {
            "success": True,
            "message": f"Trouvé {len(duplicate_details)} groupe(s) de services dupliqués",
            "data": duplicate_details
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la recherche de doublons: {str(e)}"
        )

@router.delete("/services/{service_id}")
def delete_service(service_id: int, confirm: bool = False, db: Session = Depends(get_db)):
    """
    Supprime un service spécifique.
    ⚠️ ATTENTION: Vérifiez qu'aucune réservation n'utilise ce service.
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation requise. Ajoutez ?confirm=true pour confirmer la suppression."
        )
    
    try:
        # Vérifier si le service existe
        service = db.query(Service).filter(Service.id == service_id).first()
        if not service:
            raise HTTPException(
                status_code=404,
                detail="Service non trouvé"
            )
        
        # Vérifier s'il y a des réservations liées
        from app.models import Booking
        booking_count = db.query(Booking).filter(Booking.service_id == service_id).count()
        
        if booking_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Impossible de supprimer: {booking_count} réservation(s) utilisent ce service"
            )
        
        service_name = service.name
        db.delete(service)
        db.commit()
        
        return {
            "success": True,
            "message": f"Service '{service_name}' supprimé avec succès",
            "data": {
                "deleted_service_id": service_id,
                "deleted_service_name": service_name
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la suppression du service: {str(e)}"
        )

@router.get("/rooms/all")
def list_all_rooms(db: Session = Depends(get_db)):
    """
    Liste toutes les salles avec leurs détails complets.
    """
    try:
        from app.models import Room, Booking
        
        rooms = db.query(Room).all()
        
        room_details = []
        for room in rooms:
            # Compter les réservations liées
            booking_count = db.query(Booking).filter(Booking.room_id == room.id).count()
            
            room_details.append({
                "id": room.id,
                "name": room.name,
                "description": room.description,
                "room_type": room.room_type.value if hasattr(room.room_type, 'value') else str(room.room_type),
                "capacity": room.capacity,
                "is_active": room.is_active,
                "booking_count": booking_count
            })
        
        return {
            "success": True,
            "message": f"Trouvé {len(room_details)} salle(s)",
            "data": room_details
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la récupération des salles: {str(e)}"
        )

@router.get("/rooms/duplicates")
def find_duplicate_rooms(db: Session = Depends(get_db)):
    """
    Trouve les salles en double (même nom et même type).
    """
    try:
        from sqlalchemy import func
        from app.models import Room
        
        # Trouver les salles avec le même nom et type
        duplicates_query = db.query(
            Room.name,
            Room.room_type,
            func.count(Room.id).label('count')
        ).group_by(
            Room.name, 
            Room.room_type
        ).having(
            func.count(Room.id) > 1
        ).all()
        
        duplicate_details = []
        for duplicate in duplicates_query:
            rooms = db.query(Room).filter(
                Room.name == duplicate.name,
                Room.room_type == duplicate.room_type
            ).all()
            
            duplicate_details.append({
                "room_name": duplicate.name,
                "room_type": duplicate.room_type,
                "count": duplicate.count,
                "rooms": [
                    {
                        "id": r.id,
                        "name": r.name,
                        "room_type": r.room_type.value if hasattr(r.room_type, 'value') else str(r.room_type),
                        "is_active": r.is_active
                    } for r in rooms
                ]
            })
        
        return {
            "success": True,
            "message": f"Trouvé {len(duplicate_details)} groupe(s) de salles dupliquées",
            "data": duplicate_details
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la recherche de doublons: {str(e)}"
        )

@router.delete("/rooms/{room_id}")
def delete_room(room_id: int, confirm: bool = False, db: Session = Depends(get_db)):
    """
    Supprime une salle spécifique.
    ⚠️ ATTENTION: Vérifiez qu'aucune réservation n'utilise cette salle.
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation requise. Ajoutez ?confirm=true pour confirmer la suppression."
        )
    
    try:
        from app.models import Room, Booking
        
        # Vérifier si la salle existe
        room = db.query(Room).filter(Room.id == room_id).first()
        if not room:
            raise HTTPException(
                status_code=404,
                detail="Salle non trouvée"
            )
        
        # Vérifier s'il y a des réservations liées
        booking_count = db.query(Booking).filter(Booking.room_id == room_id).count()
        
        if booking_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Impossible de supprimer: {booking_count} réservation(s) utilisent cette salle"
            )
        
        room_name = room.name
        db.delete(room)
        db.commit()
        
        return {
            "success": True,
            "message": f"Salle '{room_name}' supprimée avec succès",
            "data": {
                "deleted_room_id": room_id,
                "deleted_room_name": room_name
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la suppression de la salle: {str(e)}"
        )
