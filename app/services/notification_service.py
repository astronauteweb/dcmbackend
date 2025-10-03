"""
Service de gestion des notifications backoffice

Ce service permet de créer et gérer les notifications pour les événements
critiques du système (nouvelles réservations, paiements échoués, etc.)
"""

from sqlalchemy.orm import Session
from app.models import Notification, NotificationType, NotificationPriority, Booking, GiftVoucher
from typing import Optional, Dict, Any
import json
from datetime import datetime


class NotificationService:
    """Service centralisé pour la gestion des notifications"""
    
    @staticmethod
    def create_notification(
        db: Session,
        type: NotificationType,
        title: str,
        message: str,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        booking_id: Optional[int] = None,
        voucher_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Notification:
        """
        Créer une nouvelle notification
        
        Args:
            db: Session de base de données
            type: Type de notification (enum NotificationType)
            title: Titre court de la notification
            message: Message détaillé
            priority: Niveau de priorité (défaut: MEDIUM)
            booking_id: ID de la réservation concernée (optionnel)
            voucher_id: ID du bon cadeau concerné (optionnel)
            metadata: Données supplémentaires en JSON (optionnel)
        
        Returns:
            Notification créée
        """
        notification = Notification(
            type=type,
            priority=priority,
            title=title,
            message=message,
            booking_id=booking_id,
            voucher_id=voucher_id,
            extra_data=json.dumps(metadata) if metadata else None,
            is_read=False,
            created_at=datetime.utcnow()
        )
        
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        return notification
    
    @staticmethod
    def create_new_booking_notification(db: Session, booking: Booking) -> Notification:
        """
        Créer une notification pour une nouvelle réservation
        
        Args:
            db: Session de base de données
            booking: Objet Booking
        
        Returns:
            Notification créée
        """
        # Charger le service si nécessaire
        if not hasattr(booking, 'service') or booking.service is None:
            from app.models import Service
            booking.service = db.query(Service).filter(Service.id == booking.service_id).first()
        
        # Charger les praticiens si nécessaire
        if not hasattr(booking, 'practitioners') or not booking.practitioners:
            from app.models import Practitioner
            booking.practitioners = db.query(Practitioner).join(
                Practitioner.bookings
            ).filter(Booking.id == booking.id).all()
        
        service_name = booking.service.name if booking.service else "Service inconnu"
        date_str = booking.start_datetime.strftime('%d/%m/%Y à %H:%M') if booking.start_datetime else "Date inconnue"
        practitioners_names = [p.name for p in booking.practitioners] if booking.practitioners else []
        
        # Vérifier si la réservation utilise un bon cadeau
        has_voucher = booking.gift_voucher_id is not None

        recipient_name = None
        purchaser_name = None

        if has_voucher:
            # S'assurer que le bon cadeau est chargé
            if not getattr(booking, "gift_voucher", None):
                booking.gift_voucher = db.query(GiftVoucher).filter(GiftVoucher.id == booking.gift_voucher_id).first()

            if booking.gift_voucher:
                recipient_first = booking.gift_voucher.recipient_firstname or ""
                recipient_last = booking.gift_voucher.recipient_lastname or ""
                purchaser_first = booking.gift_voucher.purchaser_firstname or ""
                purchaser_last = booking.gift_voucher.purchaser_name or ""

                recipient_name = (recipient_first + " " + recipient_last).strip() or None
                purchaser_name = (purchaser_first + " " + purchaser_last).strip() or None

        display_customer_name = recipient_name or booking.customer_name
        
        return NotificationService.create_notification(
            db=db,
            type=NotificationType.NEW_BOOKING,
            title=f"Nouvelle réservation : {service_name}",
            message=f"{display_customer_name} a réservé {service_name}",
            priority=NotificationPriority.MEDIUM,
            booking_id=booking.id,
            metadata={
                "customer_name": display_customer_name,
                "voucher_recipient_name": recipient_name,
                "voucher_purchaser_name": purchaser_name,
                "customer_email": booking.customer_email,
                "service_name": service_name,
                "practitioners": practitioners_names,
                "start_datetime": booking.start_datetime.isoformat() if booking.start_datetime else None,
                "start_datetime_formatted": date_str,
                "amount": booking.amount_paid_cents / 100 if booking.amount_paid_cents else 0,
                "has_voucher": has_voucher
            }
        )
    
    @staticmethod
    def create_payment_failed_notification(db: Session, booking: Booking) -> Notification:
        """
        Créer une notification pour un paiement échoué
        
        Args:
            db: Session de base de données
            booking: Objet Booking
        
        Returns:
            Notification créée avec priorité HIGH
        """
        service_name = booking.service.name if booking.service else "Service inconnu"
        
        # Charger les praticiens
        if not hasattr(booking, 'practitioners') or not booking.practitioners:
            from app.models import Practitioner
            booking.practitioners = db.query(Practitioner).join(
                Practitioner.bookings
            ).filter(Booking.id == booking.id).all()
        
        practitioners_names = [p.name for p in booking.practitioners] if booking.practitioners else []
        
        return NotificationService.create_notification(
            db=db,
            type=NotificationType.PAYMENT_FAILED,
            title=f"Paiement échoué : {service_name}",
            message=f"Le paiement de {booking.customer_name} a échoué. La réservation a été annulée.",
            priority=NotificationPriority.HIGH,
            booking_id=booking.id,
            metadata={
                "customer_name": booking.customer_name,
                "customer_email": booking.customer_email,
                "service_name": service_name,
                "amount": booking.amount_paid_cents / 100 if booking.amount_paid_cents else 0,
                "practitioners": practitioners_names
            }
        )
    
    @staticmethod
    def create_booking_canceled_notification(
        db: Session, 
        booking: Booking, 
        reason: str = "Annulation client"
    ) -> Notification:
        """
        Créer une notification pour une réservation annulée
        
        Args:
            db: Session de base de données
            booking: Objet Booking
            reason: Raison de l'annulation
        
        Returns:
            Notification créée
        """
        service_name = booking.service.name if booking.service else "Service inconnu"
        
        # Charger les praticiens
        if not hasattr(booking, 'practitioners') or not booking.practitioners:
            from app.models import Practitioner
            booking.practitioners = db.query(Practitioner).join(
                Practitioner.bookings
            ).filter(Booking.id == booking.id).all()
        
        practitioners_names = [p.name for p in booking.practitioners] if booking.practitioners else []
        
        return NotificationService.create_notification(
            db=db,
            type=NotificationType.BOOKING_CANCELED,
            title=f"Réservation annulée : {service_name}",
            message=f"La réservation de {booking.customer_name} a été annulée. Raison: {reason}",
            priority=NotificationPriority.MEDIUM,
            booking_id=booking.id,
            metadata={
                "customer_name": booking.customer_name,
                "customer_email": booking.customer_email,
                "service_name": service_name,
                "reason": reason,
                "practitioners": practitioners_names
            }
        )
    
    @staticmethod
    def create_payment_reversed_notification(
        db: Session, 
        booking: Booking, 
        reason: str = "Paiement annulé par Stripe"
    ) -> Notification:
        """
        Créer une notification CRITIQUE pour un paiement annulé APRÈS validation
        
        Ce cas est critique car la réservation était confirmée et le client/praticien
        ont été notifiés. Il faut agir rapidement.
        
        Args:
            db: Session de base de données
            booking: Objet Booking
            reason: Raison de l'annulation
        
        Returns:
            Notification créée avec priorité CRITICAL
        """
        service_name = booking.service.name if booking.service else "Service inconnu"
        
        # Charger les praticiens
        if not hasattr(booking, 'practitioners') or not booking.practitioners:
            from app.models import Practitioner
            booking.practitioners = db.query(Practitioner).join(
                Practitioner.bookings
            ).filter(Booking.id == booking.id).all()
        
        practitioners_names = [p.name for p in booking.practitioners] if booking.practitioners else []
        date_str = booking.start_datetime.strftime('%d/%m/%Y à %H:%M') if booking.start_datetime else "Date inconnue"
        
        return NotificationService.create_notification(
            db=db,
            type=NotificationType.PAYMENT_REVERSED,
            title=f"🚨 URGENT - Paiement annulé : {service_name}",
            message=f"ATTENTION : Le paiement de {booking.customer_name} a été annulé APRÈS validation. Réservation du {date_str}. Action requise !",
            priority=NotificationPriority.CRITICAL,
            booking_id=booking.id,
            metadata={
                "customer_name": booking.customer_name,
                "customer_email": booking.customer_email,
                "service_name": service_name,
                "start_datetime": booking.start_datetime.isoformat() if booking.start_datetime else None,
                "start_datetime_formatted": date_str,
                "reason": reason,
                "amount": booking.amount_paid_cents / 100 if booking.amount_paid_cents else 0,
                "practitioners": practitioners_names,
                "stripe_payment_intent_id": booking.stripe_payment_intent_id
            }
        )
    
    @staticmethod
    def create_payment_pending_timeout_notification(db: Session, booking: Booking) -> Notification:
        """
        Créer une notification pour un paiement en attente trop longtemps
        
        Args:
            db: Session de base de données
            booking: Objet Booking
        
        Returns:
            Notification créée
        """
        return NotificationService.create_notification(
            db=db,
            type=NotificationType.PAYMENT_PENDING_TIMEOUT,
            title=f"Paiement en attente - Réservation #{booking.id}",
            message=f"Le paiement de {booking.customer_name} est en attente depuis trop longtemps.",
            priority=NotificationPriority.HIGH,
            booking_id=booking.id,
            metadata={
                "customer_name": booking.customer_name,
                "customer_email": booking.customer_email,
                "stripe_payment_intent_id": booking.stripe_payment_intent_id,
                "created_at": booking.created_at.isoformat() if hasattr(booking, 'created_at') else None
            }
        )
    
    @staticmethod
    def create_new_voucher_notification(db: Session, voucher: GiftVoucher) -> Notification:
        """
        Créer une notification pour un nouveau bon cadeau acheté
        
        Args:
            db: Session de base de données
            voucher: Objet GiftVoucher
        
        Returns:
            Notification créée
        """
        # Charger le service si nécessaire
        if not hasattr(voucher, 'service') or voucher.service is None:
            from app.models import Service
            voucher.service = db.query(Service).filter(Service.id == voucher.service_id).first()
        
        service_name = voucher.service.name if voucher.service else "Service au choix"
        amount = voucher.amount_cents / 100 if voucher.amount_cents else 0
        
        # Nom complet de l'acheteur
        purchaser_fullname = f"{voucher.purchaser_firstname} {voucher.purchaser_name}" if voucher.purchaser_firstname else voucher.purchaser_name
        
        # Nom complet du bénéficiaire
        recipient_fullname = f"{voucher.recipient_firstname} {voucher.recipient_lastname}" if voucher.recipient_firstname and voucher.recipient_lastname else "Non spécifié"
        
        return NotificationService.create_notification(
            db=db,
            type=NotificationType.NEW_BOOKING,  # On utilise NEW_BOOKING pour les nouveaux achats
            title=f"Nouveau bon cadeau : {service_name}",
            message=f"{purchaser_fullname} a acheté un bon cadeau pour {recipient_fullname}",
            priority=NotificationPriority.MEDIUM,
            voucher_id=voucher.id,
            metadata={
                "voucher_number": voucher.voucher_number,
                "purchaser_email": voucher.purchaser_email,
                "purchaser_name": purchaser_fullname,
                "recipient_name": recipient_fullname,
                "service_name": service_name,
                "amount": amount,
                "stripe_payment_intent_id": voucher.stripe_payment_intent_id
            }
        )
    
    @staticmethod
    def create_voucher_payment_failed_notification(db: Session, voucher: GiftVoucher) -> Notification:
        """
        Créer une notification pour un paiement de bon cadeau échoué
        
        Args:
            db: Session de base de données
            voucher: Objet GiftVoucher
        
        Returns:
            Notification créée
        """
        return NotificationService.create_notification(
            db=db,
            type=NotificationType.PAYMENT_FAILED,
            title=f"Paiement bon cadeau échoué - {voucher.voucher_number}",
            message=f"Le paiement du bon cadeau de {voucher.purchaser_email} a échoué.",
            priority=NotificationPriority.HIGH,
            voucher_id=voucher.id,
            metadata={
                "voucher_number": voucher.voucher_number,
                "purchaser_email": voucher.purchaser_email,
                "amount": voucher.amount_cents / 100 if voucher.amount_cents else 0,
                "stripe_payment_intent_id": voucher.stripe_payment_intent_id
            }
        )
    
    @staticmethod
    def mark_as_read(db: Session, notification_id: int) -> bool:
        """
        Marquer une notification comme lue
        
        Args:
            db: Session de base de données
            notification_id: ID de la notification
        
        Returns:
            True si succès, False si notification non trouvée
        """
        notification = db.query(Notification).filter(Notification.id == notification_id).first()
        
        if not notification:
            return False
        
        notification.is_read = True
        notification.read_at = datetime.utcnow()
        db.commit()
        
        return True
    
    @staticmethod
    def mark_all_as_read(db: Session) -> int:
        """
        Marquer toutes les notifications non lues comme lues
        
        Args:
            db: Session de base de données
        
        Returns:
            Nombre de notifications marquées
        """
        count = db.query(Notification).filter(Notification.is_read == False).update({
            "is_read": True,
            "read_at": datetime.utcnow()
        })
        db.commit()
        
        return count
    
    @staticmethod
    def delete_old_notifications(db: Session, days: int = 30) -> int:
        """
        Supprimer les notifications lues de plus de X jours
        
        Args:
            db: Session de base de données
            days: Nombre de jours de rétention
        
        Returns:
            Nombre de notifications supprimées
        """
        from datetime import timedelta
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        deleted = db.query(Notification).filter(
            Notification.is_read == True,
            Notification.read_at < cutoff_date
        ).delete()
        
        db.commit()
        
        return deleted
    
    @staticmethod
    def get_unread_count(db: Session) -> int:
        """
        Obtenir le nombre de notifications non lues
        
        Args:
            db: Session de base de données
        
        Returns:
            Nombre de notifications non lues
        """
        return db.query(Notification).filter(Notification.is_read == False).count()
