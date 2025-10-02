"""
Router pour les notifications du backoffice

Endpoints pour gérer les notifications en temps réel :
- Récupération des notifications
- Compteur de non lues
- Marquage comme lu
- Suppression
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Notification, NotificationType, NotificationPriority
from app.services.notification_service import NotificationService
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import json

router = APIRouter(prefix="/backoffice/notifications", tags=["backoffice-notifications"])

# Schémas Pydantic pour les réponses

class NotificationOut(BaseModel):
    """Schéma de sortie pour une notification"""
    id: int
    type: str
    priority: str
    title: str
    message: str
    is_read: bool
    created_at: datetime
    read_at: Optional[datetime] = None
    booking_id: Optional[int] = None
    voucher_id: Optional[int] = None
    extra_data: Optional[dict] = None
    
    class Config:
        from_attributes = True
    
    @classmethod
    def from_orm(cls, notification: Notification):
        """Convertir un objet Notification en NotificationOut"""
        data = {
            "id": notification.id,
            "type": notification.type.value,
            "priority": notification.priority.value,
            "title": notification.title,
            "message": notification.message,
            "is_read": notification.is_read,
            "created_at": notification.created_at,
            "read_at": notification.read_at,
            "booking_id": notification.booking_id,
            "voucher_id": notification.voucher_id,
            "extra_data": json.loads(notification.extra_data) if notification.extra_data else None
        }
        return cls(**data)


class UnreadCountResponse(BaseModel):
    """Réponse pour le compteur de notifications non lues"""
    count: int


class MarkReadResponse(BaseModel):
    """Réponse pour le marquage comme lu"""
    success: bool
    message: str


class DeleteResponse(BaseModel):
    """Réponse pour la suppression"""
    success: bool
    message: str


# Endpoints

@router.get("/", response_model=List[NotificationOut])
async def get_notifications(
    unread_only: bool = Query(False, description="Afficher uniquement les non lues"),
    type_filter: Optional[str] = Query(None, description="Filtrer par type"),
    priority_filter: Optional[str] = Query(None, description="Filtrer par priorité"),
    limit: int = Query(50, ge=1, le=200, description="Nombre maximum de notifications"),
    offset: int = Query(0, ge=0, description="Décalage pour la pagination"),
    db: Session = Depends(get_db)
):
    """
    Récupérer les notifications du backoffice
    
    - **unread_only**: Si True, ne retourne que les notifications non lues
    - **type_filter**: Filtrer par type (new_booking, payment_failed, etc.)
    - **priority_filter**: Filtrer par priorité (low, medium, high, critical)
    - **limit**: Nombre maximum de résultats (défaut: 50, max: 200)
    - **offset**: Décalage pour la pagination
    """
    query = db.query(Notification)
    
    # Filtrer par statut de lecture
    if unread_only:
        query = query.filter(Notification.is_read == False)
    
    # Filtrer par type
    if type_filter:
        try:
            notification_type = NotificationType(type_filter)
            query = query.filter(Notification.type == notification_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Type invalide. Valeurs possibles: {[t.value for t in NotificationType]}"
            )
    
    # Filtrer par priorité
    if priority_filter:
        try:
            notification_priority = NotificationPriority(priority_filter)
            query = query.filter(Notification.priority == notification_priority)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Priorité invalide. Valeurs possibles: {[p.value for p in NotificationPriority]}"
            )
    
    # Trier par date de création (plus récentes en premier)
    query = query.order_by(Notification.created_at.desc())
    
    # Pagination
    notifications = query.offset(offset).limit(limit).all()
    
    # Convertir en schéma de sortie
    return [NotificationOut.from_orm(n) for n in notifications]


@router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(db: Session = Depends(get_db)):
    """
    Obtenir le nombre de notifications non lues
    
    Utilisé pour afficher le badge de notification dans le header
    """
    count = NotificationService.get_unread_count(db)
    return UnreadCountResponse(count=count)


@router.put("/{notification_id}/mark-read", response_model=MarkReadResponse)
async def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db)
):
    """
    Marquer une notification comme lue
    
    - **notification_id**: ID de la notification à marquer
    """
    success = NotificationService.mark_as_read(db, notification_id)
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Notification #{notification_id} non trouvée"
        )
    
    return MarkReadResponse(
        success=True,
        message=f"Notification #{notification_id} marquée comme lue"
    )


@router.put("/mark-all-read", response_model=MarkReadResponse)
async def mark_all_read(db: Session = Depends(get_db)):
    """
    Marquer toutes les notifications comme lues
    
    Utile pour "tout effacer" d'un coup
    """
    count = NotificationService.mark_all_as_read(db)
    
    return MarkReadResponse(
        success=True,
        message=f"{count} notification(s) marquée(s) comme lue(s)"
    )


@router.delete("/{notification_id}", response_model=DeleteResponse)
async def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db)
):
    """
    Supprimer une notification
    
    - **notification_id**: ID de la notification à supprimer
    """
    notification = db.query(Notification).filter(
        Notification.id == notification_id
    ).first()
    
    if not notification:
        raise HTTPException(
            status_code=404,
            detail=f"Notification #{notification_id} non trouvée"
        )
    
    db.delete(notification)
    db.commit()
    
    return DeleteResponse(
        success=True,
        message=f"Notification #{notification_id} supprimée"
    )


@router.get("/stats")
async def get_notification_stats(db: Session = Depends(get_db)):
    """
    Obtenir des statistiques sur les notifications
    
    Retourne le nombre de notifications par type et par priorité
    """
    # Compter par type
    type_counts = {}
    for notification_type in NotificationType:
        count = db.query(Notification).filter(
            Notification.type == notification_type
        ).count()
        type_counts[notification_type.value] = count
    
    # Compter par priorité
    priority_counts = {}
    for priority in NotificationPriority:
        count = db.query(Notification).filter(
            Notification.priority == priority
        ).count()
        priority_counts[priority.value] = count
    
    # Statistiques générales
    total = db.query(Notification).count()
    unread = db.query(Notification).filter(Notification.is_read == False).count()
    
    return {
        "total": total,
        "unread": unread,
        "read": total - unread,
        "by_type": type_counts,
        "by_priority": priority_counts
    }
