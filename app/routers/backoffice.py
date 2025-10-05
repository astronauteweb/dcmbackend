from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date, timedelta
from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models import PractitionerUser
from app.models import Booking, Practitioner, Service, Room, Availability, BookingStatus
from app.schemas import BookingResponse, PractitionerInfo, ServiceInfo, AvailabilityOut, CreateAdminBookingRequest
from app.services.auth_service import AuthService
from app.services.room_service import RoomService
from app.services.notification_service import NotificationService
from app.booking_service import BookingService
import logging

router = APIRouter(prefix="/backoffice", tags=["backoffice"])
auth_service = AuthService()
logger = logging.getLogger(__name__)


@router.get("/practitioners", response_model=List[PractitionerInfo])
async def get_all_practitioners(
    current_user: PractitionerUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Récupérer la liste de tous les praticiens pour les filtres du back-office.
    """
    practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
    return [PractitionerInfo(id=p.id, name=p.name) for p in practitioners]


@router.get("/availabilities", response_model=List[AvailabilityOut])
def get_availabilities(
    practitioner_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db)
):
    """
    Récupère les disponibilités avec filtres optionnels.
    """
    query = db.query(Availability)

    if practitioner_id:
        query = query.filter(Availability.practitioner_id == practitioner_id)
    
    if start_date:
        query = query.filter(Availability.start_datetime >= start_date)

    if end_date:
        query = query.filter(Availability.end_datetime <= end_date)

    return query.order_by(Availability.start_datetime).all()

@router.delete("/availabilities/{availability_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_availability(
    availability_id: int,
    db: Session = Depends(get_db)
):
    """
    Supprime une disponibilité spécifique.
    """
    availability = db.query(Availability).filter(Availability.id == availability_id).first()
    if not availability:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability not found"
        )
    
    db.delete(availability)
    db.commit()
    
    return


@router.get("/bookings", response_model=List[BookingResponse])
async def get_practitioner_bookings(
    start_date: Optional[str] = Query(None, description="Date de début (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Date de fin (YYYY-MM-DD)"),
    practitioner_ids: Optional[List[int]] = Query(None, description="Liste d'IDs de praticiens pour filtrer les réservations"),
    include_all: Optional[bool] = Query(False, description="Inclure toutes les réservations de tous les praticiens"),
    current_user: PractitionerUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Récupérer les réservations du praticien connecté.
    Filtrage automatique par praticien pour la sécurité.
    """
    try:
        # Log de l'action
        auth_service.log_action(
            db, current_user.id, "VIEW_BOOKINGS",
            resource_type="booking",
            details=f"Viewing bookings from {start_date} to {end_date}",
            success=True
        )
        
        # Construire la requête de base
        query = db.query(Booking).join(Booking.practitioners).join(Booking.service)

        # Filtrer par praticien(s)
        if practitioner_ids:
            # Si une liste d'IDs est fournie, filtrer sur ces IDs
            query = query.filter(Practitioner.id.in_(practitioner_ids))
        elif not include_all:
            # Comportement par défaut : filtrer par le praticien connecté (sauf si include_all=True)
            query = query.filter(Practitioner.id == current_user.practitioner_id)
        
        # Appliquer les filtres de date si fournis
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date)
                query = query.filter(Booking.start_datetime >= start_dt)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid start_date format. Use YYYY-MM-DD"
                )
        
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date)
                # Inclure toute la journée de fin
                end_dt = end_dt.replace(hour=23, minute=59, second=59)
                query = query.filter(Booking.start_datetime <= end_dt)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid end_date format. Use YYYY-MM-DD"
                )
        
        # Ordonner par date de début (inclure toutes les réservations, y compris annulées)
        # Le filtrage par statut sera géré côté frontend
        bookings = query.order_by(Booking.start_datetime.desc()).all()
        
        # Enrichir avec les données des salles
        room_service = RoomService(db)
        
        # Convertir en réponse
        booking_responses = []
        for booking in bookings:
            # Enrichir avec les informations de salle
            room_info = room_service.get_room_for_booking(booking)
            
            booking_response = BookingResponse(
                id=booking.id,
                service_id=booking.service_id,
                start_time=booking.start_datetime.isoformat(),
                end_time=booking.end_datetime.isoformat(),
                status=booking.status.value,
                customer_name=booking.customer_name,
                customer_email=booking.customer_email,
                customer_phone=booking.customer_phone,
                notes=booking.notes,
                created_at=booking.created_at.isoformat(),
                practitioners=[
                    PractitionerInfo(id=p.id, name=p.name) 
                    for p in booking.practitioners
                ]
            )
            
            # Ajouter les informations de service
            if booking.service:
                booking_response.service = ServiceInfo(
                    id=booking.service.id,
                    name=booking.service.name,
                    duration_minutes=booking.service.duration_minutes,
                    buffer_before_minutes=booking.service.buffer_before_minutes or 0,
                    buffer_after_minutes=booking.service.buffer_after_minutes or 0,
                    room_type_required=booking.service.room_type_required.value if booking.service.room_type_required else None
                )
            
            # Ajouter les informations de salle si disponibles
            if room_info:
                booking_response.room = {
                    "id": room_info.id,
                    "name": room_info.name,
                    "type": room_info.room_type.value if room_info.room_type else None
                }
            
            booking_responses.append(booking_response)
        
        return booking_responses
        
    except HTTPException:
        raise
    except Exception as e:
        # Log de l'erreur
        auth_service.log_action(
            db, current_user.id, "VIEW_BOOKINGS_ERROR",
            resource_type="booking",
            success=False,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/bookings/{booking_id}", response_model=BookingResponse)
async def get_booking_detail(
    booking_id: int,
    current_user: PractitionerUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Récupérer les détails d'une réservation spécifique.
    Vérification que le praticien a accès à cette réservation.
    """
    try:
        # Récupérer la réservation avec vérification d'accès
        booking = db.query(Booking).join(
            Booking.practitioners
        ).filter(
            Booking.id == booking_id,
            Practitioner.id == current_user.practitioner_id
        ).first()
        
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous ne pouvez consulter que vos propres réservations. Cette réservation n'est pas assignée à votre compte praticien."
            )
        
        # Log de l'action
        auth_service.log_action(
            db, current_user.id, "VIEW_BOOKING_DETAIL",
            resource_type="booking",
            resource_id=booking_id,
            success=True
        )
        
        # Enrichir avec les données des salles
        room_service = RoomService(db)
        room_info = room_service.get_room_for_booking(booking)
        
        booking_response = BookingResponse(
            id=booking.id,
            service_id=booking.service_id,
            start_time=booking.start_datetime.isoformat(),
            end_time=booking.end_datetime.isoformat(),
            status=booking.status.value,
            customer_name=booking.customer_name,
            customer_email=booking.customer_email,
            customer_phone=booking.customer_phone,
            notes=booking.notes,
            created_at=booking.created_at.isoformat(),
            practitioners=[
                PractitionerInfo(id=p.id, name=p.name) 
                for p in booking.practitioners
            ]
        )
        
        # Ajouter les informations de service
        if booking.service:
            booking_response.service = ServiceInfo(
                id=booking.service.id,
                name=booking.service.name,
                duration_minutes=booking.service.duration_minutes,
                buffer_before_minutes=booking.service.buffer_before_minutes or 0,
                buffer_after_minutes=booking.service.buffer_after_minutes or 0,
                room_type_required=booking.service.room_type_required.value if booking.service.room_type_required else None
            )
        
        # Ajouter les informations de salle si disponibles
        if room_info:
            booking_response.room = {
                "id": room_info.id,
                "name": room_info.name,
                "type": room_info.room_type.value if room_info.room_type else None
            }
        
        return booking_response
        
    except HTTPException:
        raise
    except Exception as e:
        # Log de l'erreur
        auth_service.log_action(
            db, current_user.id, "VIEW_BOOKING_DETAIL_ERROR",
            resource_type="booking",
            resource_id=booking_id,
            success=False,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/bookings/{booking_id}/notes")
async def update_booking_notes(
    booking_id: int,
    notes: str,
    current_user: PractitionerUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mettre à jour les notes d'une réservation.
    Seul le praticien assigné peut modifier ses réservations.
    """
    try:
        # Récupérer la réservation avec vérification d'accès
        booking = db.query(Booking).join(
            Booking.practitioners
        ).filter(
            Booking.id == booking_id,
            Practitioner.id == current_user.practitioner_id
        ).first()
        
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous ne pouvez modifier que vos propres réservations. Cette réservation n'est pas assignée à votre compte praticien."
            )
        
        # Sauvegarder l'ancienne valeur pour l'audit
        old_notes = booking.notes
        
        # Mettre à jour les notes
        booking.notes = notes
        db.commit()
        
        # Log de l'action
        auth_service.log_action(
            db, current_user.id, "UPDATE_BOOKING_NOTES",
            resource_type="booking",
            resource_id=booking_id,
            details=f"Updated notes from '{old_notes}' to '{notes}'",
            success=True
        )
        
        return {"message": "Notes updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        # Log de l'erreur
        auth_service.log_action(
            db, current_user.id, "UPDATE_BOOKING_NOTES_ERROR",
            resource_type="booking",
            resource_id=booking_id,
            success=False,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/bookings/{booking_id}")
async def cancel_booking(
    booking_id: int,
    reason: Optional[str] = None,
    current_user: PractitionerUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Annuler une réservation.
    
    Cette action :
    - Change le statut de la réservation à CANCELED
    - Garde la réservation en base pour l'historique
    - Libère automatiquement le créneau (praticiens + salle) pour de nouvelles réservations
    - Le système de slots ignore les réservations CANCELED lors de la vérification des disponibilités
    
    Seul le praticien assigné peut annuler ses réservations.
    """
    try:
        # Récupérer la réservation avec vérification d'accès
        booking = db.query(Booking).join(
            Booking.practitioners
        ).filter(
            Booking.id == booking_id,
            Practitioner.id == current_user.practitioner_id
        ).first()
        
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous ne pouvez annuler que vos propres réservations. Cette réservation n'est pas assignée à votre compte praticien."
            )
        
        # Vérifier que la réservation n'est pas déjà annulée
        if booking.status.value == "canceled":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Booking is already canceled"
            )
        
        # Récupérer les informations avant annulation pour les logs
        service_name = booking.service.name if booking.service else "Unknown"
        start_time = booking.start_datetime.isoformat()
        practitioners_names = [p.name for p in booking.practitioners]
        
        # Annuler la réservation
        from app.models import BookingStatus
        booking.status = BookingStatus.CANCELED
        
        # Ajouter la raison dans les notes si fournie
        if reason:
            cancellation_note = f"[CANCELED by {current_user.practitioner.name}] {reason}"
            if booking.notes:
                booking.notes += f"\n{cancellation_note}"
            else:
                booking.notes = cancellation_note
        
        db.commit()
        
        # Créer une notification pour l'annulation
        try:
            cancellation_reason = f"Annulé par {current_user.practitioner.name}" + (f": {reason}" if reason else "")
            NotificationService.create_booking_canceled_notification(
                db=db,
                booking=booking,
                reason=cancellation_reason
            )
        except Exception as e:
            logger.error(f"Erreur création notification annulation: {e}")
        
        # Log détaillé pour confirmer la libération du créneau
        logger.info(
            f"Booking #{booking_id} canceled - Service: {service_name}, "
            f"Time: {start_time}, Practitioners: {', '.join(practitioners_names)}. "
            f"Slot is now available for new bookings."
        )
        
        # Log de l'action
        auth_service.log_action(
            db, current_user.id, "CANCEL_BOOKING",
            resource_type="booking",
            resource_id=booking_id,
            details=f"Booking canceled. Service: {service_name}, Time: {start_time}. Reason: {reason}" if reason else f"Booking canceled. Service: {service_name}, Time: {start_time}",
            success=True
        )
        
        return {
            "message": "Booking canceled successfully",
            "slot_released": True,
            "details": "The time slot is now available for new bookings"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Log de l'erreur
        auth_service.log_action(
            db, current_user.id, "CANCEL_BOOKING_ERROR",
            resource_type="booking",
            resource_id=booking_id,
            success=False,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/bookings", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_admin_booking(
    booking_request: CreateAdminBookingRequest,
    current_user: PractitionerUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Créer une réservation depuis le back-office (bypass paiement).
    
    Cette route permet aux praticiens authentifiés de créer des réservations
    manuellement sans passer par le processus de paiement Stripe.
    
    - Vérifie la disponibilité des créneaux (praticiens + salles)
    - Applique les mêmes règles métier que les réservations publiques
    - Statut directement à CONFIRMED
    - Logs d'audit pour traçabilité
    """
    try:
        logger.info(f"Admin booking request by {current_user.email} - Service ID: {booking_request.service_id}, Start: {booking_request.start_time}")
        
        # Parse le datetime et convertir en UTC naive
        start_time = datetime.fromisoformat(booking_request.start_time.replace('Z', '+00:00'))
        if start_time.tzinfo is not None:
            start_time = start_time.replace(tzinfo=None)
        
        # Récupérer le service
        service = db.query(Service).filter(Service.id == booking_request.service_id).first()
        if not service:
            raise HTTPException(status_code=404, detail="Service non trouvé")
        
        # Calculer l'heure de fin du service (sans buffers pour la réservation)
        service_end_time = start_time + timedelta(minutes=service.duration_minutes)
        
        # Calculer la période totale avec buffers pour vérifier les disponibilités
        total_duration = service.duration_minutes + service.buffer_before_minutes + service.buffer_after_minutes
        buffer_start_time = start_time
        buffer_end_time = start_time + timedelta(minutes=total_duration)
        
        # Vérifier d'abord la disponibilité des salles (avec buffers)
        room_service = RoomService(db)
        if not room_service.is_room_available_for_service(service, buffer_start_time, buffer_end_time):
            raise HTTPException(
                status_code=409, 
                detail="Aucune salle disponible pour ce service sur ce créneau"
            )
        
        # Assigner les praticiens (avec buffers pour vérifier les disponibilités)
        booking_service = BookingService(db)
        assigned_practitioners = booking_service.assign_practitioners_for_booking(
            booking_request.service_id, start_time, service_end_time
        )
        
        if not assigned_practitioners:
            logger.warning(f"Aucun praticien disponible pour le créneau {start_time} - {service_end_time}")
            raise HTTPException(
                status_code=409, 
                detail="Aucun praticien disponible pour ce créneau"
            )
        
        # Construire les notes complètes
        notes = booking_request.notes or ""
        if booking_request.admin_notes:
            admin_note = f"[ADMIN - {current_user.practitioner.name}] {booking_request.admin_notes}"
            notes = f"{notes}\n{admin_note}" if notes else admin_note
        
        # Créer la réservation avec statut CONFIRMED (bypass paiement)
        new_booking = Booking(
            service_id=booking_request.service_id,
            start_datetime=start_time,
            end_datetime=service_end_time,
            status=BookingStatus.CONFIRMED,  # Directement confirmé
            customer_name=booking_request.customer_name,
            customer_email=booking_request.customer_email,
            customer_phone=booking_request.customer_phone,
            notes=notes,
            created_at=datetime.utcnow(),
            payment_status="admin_bypass",  # Indicateur de création manuelle
            hold_expires_at=None
        )
        
        db.add(new_booking)
        db.flush()
        
        # Assigner les praticiens
        practitioners = db.query(Practitioner).filter(
            Practitioner.id.in_(assigned_practitioners)
        ).all()
        new_booking.practitioners = practitioners
        
        # Assigner une salle disponible
        assigned_room = room_service.assign_room_to_booking(new_booking, service)
        if not assigned_room:
            db.rollback()
            raise HTTPException(
                status_code=409, 
                detail="Impossible d'assigner une salle pour cette réservation"
            )
        
        db.commit()
        db.refresh(new_booking)
        
        # Log de l'action
        auth_service.log_action(
            db, current_user.id, "CREATE_ADMIN_BOOKING",
            resource_type="booking",
            resource_id=new_booking.id,
            details=f"Admin booking created for {booking_request.customer_name} - Service: {service.name}",
            success=True
        )
        
        # Enrichir avec les données des salles
        room_info = room_service.get_room_for_booking(new_booking)
        
        # Construire la réponse
        booking_response = BookingResponse(
            id=new_booking.id,
            service_id=new_booking.service_id,
            start_time=new_booking.start_datetime.isoformat(),
            end_time=new_booking.end_datetime.isoformat(),
            status=new_booking.status.value,
            customer_name=new_booking.customer_name,
            customer_email=new_booking.customer_email,
            customer_phone=new_booking.customer_phone,
            notes=new_booking.notes,
            created_at=new_booking.created_at.isoformat(),
            practitioners=[
                PractitionerInfo(id=p.id, name=p.name) 
                for p in new_booking.practitioners
            ]
        )
        
        # Ajouter les informations de service
        if new_booking.service:
            booking_response.service = ServiceInfo(
                id=new_booking.service.id,
                name=new_booking.service.name,
                duration_minutes=new_booking.service.duration_minutes,
                buffer_before_minutes=new_booking.service.buffer_before_minutes or 0,
                buffer_after_minutes=new_booking.service.buffer_after_minutes or 0,
                room_type_required=new_booking.service.room_type_required.value if new_booking.service.room_type_required else None
            )
        
        # Ajouter les informations de salle si disponibles
        if room_info:
            booking_response.room = {
                "id": room_info.id,
                "name": room_info.name,
                "type": room_info.room_type.value if room_info.room_type else None
            }
        
        logger.info(f"Admin booking created successfully: ID {new_booking.id}")
        return booking_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating admin booking: {str(e)}")
        # Log de l'erreur
        auth_service.log_action(
            db, current_user.id, "CREATE_ADMIN_BOOKING_ERROR",
            resource_type="booking",
            success=False,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la création de la réservation: {str(e)}"
        )


@router.get("/dashboard/stats")
async def get_dashboard_stats(
    current_user: PractitionerUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Récupérer les statistiques du tableau de bord pour le praticien connecté.
    """
    try:
        from sqlalchemy import func
        from app.models import BookingStatus
        
        # Statistiques des réservations du praticien
        base_query = db.query(Booking).join(
            Booking.practitioners
        ).filter(
            Practitioner.id == current_user.practitioner_id
        )
        
        # Réservations aujourd'hui
        today = datetime.now().date()
        today_bookings = base_query.filter(
            func.date(Booking.start_datetime) == today,
            Booking.status == BookingStatus.CONFIRMED
        ).count()
        
        # Réservations cette semaine
        from datetime import timedelta
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        week_bookings = base_query.filter(
            func.date(Booking.start_datetime) >= week_start,
            func.date(Booking.start_datetime) <= week_end,
            Booking.status == BookingStatus.CONFIRMED
        ).count()
        
        # Réservations ce mois
        month_start = today.replace(day=1)
        month_bookings = base_query.filter(
            func.date(Booking.start_datetime) >= month_start,
            Booking.status == BookingStatus.CONFIRMED
        ).count()
        
        # Réservations annulées ce mois
        canceled_bookings = base_query.filter(
            func.date(Booking.start_datetime) >= month_start,
            Booking.status == BookingStatus.CANCELED
        ).count()
        
        # Statistiques des bons cadeaux
        from app.models import GiftVoucher, GiftVoucherStatus
        
        # Bons cadeaux valides en attente d'utilisation
        valid_vouchers = db.query(GiftVoucher).filter(
            GiftVoucher.status == GiftVoucherStatus.VALID,
            GiftVoucher.payment_status == "paid",
            GiftVoucher.expires_at >= today
        ).count()
        
        # Bons cadeaux utilisés ce mois
        used_vouchers_month = db.query(GiftVoucher).filter(
            GiftVoucher.status == GiftVoucherStatus.USED,
            func.date(GiftVoucher.used_at) >= month_start
        ).count()
        
        # Bons cadeaux expirés ce mois
        expired_vouchers_month = db.query(GiftVoucher).filter(
            GiftVoucher.status == GiftVoucherStatus.EXPIRED,
            func.date(GiftVoucher.expires_at) >= month_start,
            func.date(GiftVoucher.expires_at) <= today
        ).count()
        
        # Prochaines réservations (7 prochains jours)
        next_week = today + timedelta(days=7)
        upcoming_bookings = base_query.filter(
            func.date(Booking.start_datetime) > today,
            func.date(Booking.start_datetime) <= next_week,
            Booking.status == BookingStatus.CONFIRMED
        ).order_by(Booking.start_datetime).limit(5).all()
        
        upcoming_list = []
        for booking in upcoming_bookings:
            upcoming_list.append({
                "id": booking.id,
                "customer_name": booking.customer_name,
                "service_name": booking.service.name if booking.service else "Service inconnu",
                "start_time": booking.start_datetime.isoformat(),
                "date": booking.start_datetime.strftime("%d/%m/%Y"),
                "time": booking.start_datetime.strftime("%H:%M")
            })
        
        # Log de l'action
        auth_service.log_action(
            db, current_user.id, "VIEW_DASHBOARD",
            success=True
        )
        
        return {
            "today_bookings": today_bookings,
            "week_bookings": week_bookings,
            "month_bookings": month_bookings,
            "canceled_bookings": canceled_bookings,
            "valid_vouchers": valid_vouchers,
            "used_vouchers_month": used_vouchers_month,
            "expired_vouchers_month": expired_vouchers_month,
            "upcoming_bookings": upcoming_list,
            "practitioner_name": current_user.practitioner.name
        }
        
    except Exception as e:
        # Log de l'erreur
        auth_service.log_action(
            db, current_user.id, "VIEW_DASHBOARD_ERROR",
            success=False,
            error_message=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
