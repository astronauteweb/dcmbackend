from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import get_db
from app.models import Service, Booking, BookingStatus, Practitioner
from app.booking_service import BookingService
from app.services.room_service import RoomService
from app.schemas import CreateBookingRequest, BookingResponse, SlotResponse, PractitionerInfo
from app.services.email_service import email_service, EmailServiceError
from app.services import email_templates

router = APIRouter(tags=["bookings"])


@router.get("/services-basic", response_model=List[dict])
def get_services(db: Session = Depends(get_db)):
    """[DEPRECATED] Ancien endpoint minimal des services. Utilisez plutôt /api/services (schéma ServiceOut)."""
    services = db.query(Service).filter(Service.is_active == True).all()
    return [
        {
            "id": service.id,
            "name": service.name,
            "description": service.description,
            "duration_minutes": service.duration_minutes,
            "requires_practitioners": service.requires_practitioners,
            "buffer_before_minutes": service.buffer_before_minutes,
            "buffer_after_minutes": service.buffer_after_minutes
        }
        for service in services
    ]

@router.get("/slots", response_model=List[SlotResponse])
def get_available_slots(
    service_id: int = Query(..., description="ID du service"),
    date: str = Query(..., description="Date au format YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    """
    Récupère les créneaux disponibles pour un service donné sur une date.
    """
    try:
        # Parse la date
        target_date = datetime.fromisoformat(date)
        start_of_day = target_date.replace(hour=8, minute=0, second=0, microsecond=0)
        end_of_day = target_date.replace(hour=18, minute=0, second=0, microsecond=0)
        
        # Utiliser le service de réservation
        booking_service = BookingService(db)
        slots = booking_service.get_available_slots(service_id, start_of_day, end_of_day)
        
        return [SlotResponse(**slot) for slot in slots]
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Format de date invalide. Utilisez YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors du calcul des créneaux: {str(e)}")

@router.post("/bookings", response_model=BookingResponse)
def create_booking(
    booking_request: CreateBookingRequest,
    db: Session = Depends(get_db)
):
    """
    Crée une nouvelle réservation.
    """
    import logging
    import sys
    # Configuration forcée du logger pour le débogage
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    try:
        logger.info(f"Booking request - Service ID: {booking_request.service_id}, Start: {booking_request.start_time}")
        # Parse le datetime et convertir en UTC naive
        start_time = datetime.fromisoformat(booking_request.start_time.replace('Z', '+00:00'))
        if start_time.tzinfo is not None:
            start_time = start_time.replace(tzinfo=None)  # Convertir en naive datetime
        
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
        
        # Créer la réservation
        # Le statut par défaut est PENDING_HOLD pour bloquer le créneau temporairement.
        # Le statut passera à CONFIRMED après un paiement réussi.
        new_booking = Booking(
            service_id=booking_request.service_id,
            start_datetime=start_time,
            end_datetime=service_end_time,
            status=BookingStatus.PENDING_HOLD,  # Changé de CONFIRMED à PENDING_HOLD
            customer_name=booking_request.customer_name,
            customer_email=booking_request.customer_email,
            customer_phone=booking_request.customer_phone,
            notes=booking_request.notes,
            created_at=datetime.utcnow(),
            hold_expires_at=datetime.utcnow() + timedelta(minutes=15)  # Ajout d'une expiration
        )
        
        db.add(new_booking)
        db.flush()  # Pour obtenir l'ID

        # Utiliser le bon cadeau si fourni
        voucher_used = False
        voucher_amount = None
        if booking_request.voucher_number:
            from app.services.gift_voucher_service import GiftVoucherService
            voucher_service = GiftVoucherService(db)
            use_result = voucher_service.use_voucher(booking_request.voucher_number, new_booking.id)
            if not use_result.get("success"):
                db.rollback()
                raise HTTPException(status_code=409, detail=use_result.get("error", "Erreur lors de l'utilisation du bon cadeau"))
            new_booking.payment_status = "paid"
            new_booking.status = BookingStatus.CONFIRMED
            new_booking.hold_expires_at = None
            voucher_amount = use_result.get("amount_cents")
            if voucher_amount is not None:
                new_booking.amount_paid_cents = voucher_amount
            # Assigner le gift_voucher_id à la réservation
            voucher = use_result.get("voucher")
            if voucher:
                new_booking.gift_voucher_id = voucher.id
            voucher_used = True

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

        if voucher_used:
            # Créer une notification pour la réservation avec bon cadeau
            try:
                from app.services.notification_service import NotificationService
                NotificationService.create_new_booking_notification(db, new_booking)
            except Exception as e:
                logger.error(f"Erreur création notification pour réservation avec bon cadeau: {e}")
            
            try:
                subject, html_body, text_body = email_templates.booking_payment_success_email(new_booking)
                recipients = [addr for addr in [new_booking.customer_email] if addr]
                if recipients:
                    email_service.send_email(
                        to=recipients,
                        subject=subject,
                        html_body=html_body,
                        text_body=text_body,
                    )
            except EmailServiceError as email_exc:
                logger.error(f"Echec d'envoi de l'email de confirmation pour la réservation {new_booking.id}: {email_exc}")
        
        logger.info(f"Booking créé avec ID: {new_booking.id}")
        logger.info(f"Praticiens assignés: {[p.name for p in new_booking.practitioners]}")
        
        response = BookingResponse(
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
            practitioners=[PractitionerInfo(id=p.id, name=p.name) for p in new_booking.practitioners]
        )
        
        logger.info(f"BookingResponse créé: {response}")
        return response
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Format de date invalide: {str(e)}")
    except Exception as e:
        logger.error(f"Erreur lors de la création de booking: {str(e)}")
        logger.error(f"Type d'erreur: {type(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erreur lors de la création: {str(e)}")

@router.get("/bookings", response_model=List[BookingResponse])
def get_all_bookings(
    status: str = Query(None, description="Filtrer par statut (confirmed, canceled, pending_hold)"),
    practitioner_id: int = Query(None, description="Filtrer par praticien"),
    date_from: str = Query(None, description="Date de début au format YYYY-MM-DD"),
    date_to: str = Query(None, description="Date de fin au format YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    """
    Récupère la liste des réservations avec filtres optionnels.
    """
    query = db.query(Booking)
    
    # Filtre par statut
    if status:
        try:
            status_enum = BookingStatus(status.lower())
            query = query.filter(Booking.status == status_enum)
        except ValueError:
            raise HTTPException(status_code=400, detail="Statut invalide")
    
    # Filtre par praticien
    if practitioner_id:
        query = query.join(Booking.practitioners).filter(
            Practitioner.id == practitioner_id
        )
    
    # Filtre par période
    if date_from:
        try:
            start_date = datetime.fromisoformat(date_from)
            query = query.filter(Booking.start_datetime >= start_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Format date_from invalide")
    
    if date_to:
        try:
            end_date = datetime.fromisoformat(date_to).replace(hour=23, minute=59, second=59)
            query = query.filter(Booking.start_datetime <= end_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Format date_to invalide")
    
    bookings = query.order_by(Booking.start_datetime.desc()).all()
    
    return [
        BookingResponse(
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
            practitioners=[PractitionerInfo(id=p.id, name=p.name) for p in booking.practitioners]
        )
        for booking in bookings
    ]

@router.get("/bookings/{booking_id}", response_model=BookingResponse)
def get_booking_by_id(
    booking_id: int,
    db: Session = Depends(get_db)
):
    """
    Récupère une réservation spécifique par son ID.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Réservation non trouvée")
    
    return BookingResponse(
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
        practitioners=[PractitionerInfo(id=p.id, name=p.name) for p in booking.practitioners]
    )

@router.get("/practitioners", response_model=List[dict])
def get_practitioners(db: Session = Depends(get_db)):
    """Récupère la liste des praticiens."""
    practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
    return [
        {
            "id": practitioner.id,
            "name": practitioner.name,
            "email": practitioner.email,
            "is_active": practitioner.is_active,
            "calendar_color": practitioner.calendar_color
        }
        for practitioner in practitioners
    ]

@router.delete("/bookings", response_model=dict)
def delete_all_bookings(db: Session = Depends(get_db)):
    """
    Supprime toutes les réservations de la base de données.
    ATTENTION: Cette opération est irréversible !
    """
    try:
        # Compter le nombre de réservations avant suppression
        count = db.query(Booking).count()
        
        # Récupérer toutes les réservations et supprimer une par une
        # pour respecter les relations SQLAlchemy
        bookings = db.query(Booking).all()
        for booking in bookings:
            # Nettoyer les relations
            booking.practitioners.clear()
            # Supprimer la réservation
            db.delete(booking)
        
        db.commit()
        
        return {
            "message": f"Toutes les réservations ont été supprimées avec succès",
            "deleted_count": count
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erreur lors de la suppression: {str(e)}")

@router.delete("/bookings/{booking_id}")
def delete_booking(
    booking_id: int,
    db: Session = Depends(get_db)
):
    """
    Supprime complètement une réservation de la base de données.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Réservation non trouvée")
    
    # Supprimer les relations avec les praticiens
    booking.practitioners.clear()
    
    # Supprimer le booking
    db.delete(booking)
    db.commit()
    
    return {"message": "Réservation supprimée avec succès"}

@router.patch("/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    cancel_payment_intent: bool = False,
    db: Session = Depends(get_db)
):
    """
    Annule une réservation (change le statut à CANCELED).
    Si cancel_payment_intent=True, annule aussi le PaymentIntent Stripe associé.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Réservation non trouvée")
    
    if booking.status == BookingStatus.CANCELED:
        raise HTTPException(status_code=400, detail="Réservation déjà annulée")
    
    # Annuler le PaymentIntent Stripe si demandé et présent
    payment_intent_canceled = False
    if cancel_payment_intent and booking.stripe_payment_intent_id:
        try:
            import stripe
            from app.core.config import settings
            
            if settings.stripe_secret_key:
                stripe.api_key = settings.stripe_secret_key
                pi = stripe.PaymentIntent.retrieve(booking.stripe_payment_intent_id)
                
                if pi.status in ["requires_payment_method", "requires_confirmation", "requires_action", "processing"]:
                    stripe.PaymentIntent.cancel(booking.stripe_payment_intent_id)
                    booking.payment_status = "canceled"
                    payment_intent_canceled = True
        except Exception as e:
            # Log l'erreur mais ne pas faire échouer l'annulation de la réservation
            print(f"Erreur lors de l'annulation du PaymentIntent: {e}")
    
    booking.status = BookingStatus.CANCELED
    db.commit()
    
    result = {"message": "Réservation annulée avec succès"}
    if cancel_payment_intent:
        result["payment_intent_canceled"] = payment_intent_canceled
    
    return result
