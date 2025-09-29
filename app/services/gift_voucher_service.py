"""
Service pour la gestion des bons cadeaux
"""

import secrets
import string
from datetime import datetime, date, timedelta
from typing import Optional, List

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models import GiftVoucher, GiftVoucherStatus, Booking, Service
from app.services.email_service import email_service, EmailServiceError, EmailAttachment
from app.services import email_templates
from app.services.voucher_pdf import generate_voucher_pdf


class GiftVoucherService:
    """Service pour gérer les bons cadeaux"""

    DEFAULT_VALIDITY_MONTHS = 12  # 12 mois de validité
    VOUCHER_NUMBER_LENGTH = 12    # Longueur du numéro de bon
    
    def __init__(self, db: Session):
        self.db = db
    
    def generate_voucher_number(self) -> str:
        """
        Génère un numéro de bon cadeau unique
        
        Returns:
            Numéro de bon unique (format: XXXX-XXXX-XXXX)
        """
        while True:
            # Générer un code aléatoire avec lettres majuscules et chiffres
            chars = string.ascii_uppercase + string.digits
            code = ''.join(secrets.choice(chars) for _ in range(self.VOUCHER_NUMBER_LENGTH))
            
            # Formater avec des tirets pour la lisibilité
            formatted_code = f"{code[:4]}-{code[4:8]}-{code[8:]}"
            
            # Vérifier l'unicité
            existing = self.db.query(GiftVoucher).filter(
                GiftVoucher.voucher_number == formatted_code
            ).first()
            
            if not existing:
                return formatted_code
    
    def create_gift_voucher(
        self,
        amount_cents: int,
        service_id: Optional[int],
        purchaser_firstname: str,
        purchaser_name: str,
        purchaser_email: str,
        purchaser_phone: Optional[str] = None,
        recipient_firstname: Optional[str] = None,
        recipient_lastname: Optional[str] = None,
        recipient_email: Optional[str] = None,
        personal_message: Optional[str] = None,
        validity_months: int = DEFAULT_VALIDITY_MONTHS
    ) -> GiftVoucher:
        """
        Crée un nouveau bon cadeau
        
        Args:
            amount_cents: Montant en centimes
            service_id: ID du service pour lequel le bon est valable
            purchaser_firstname: Prénom de l'acheteur
            purchaser_name: Nom de l'acheteur
            purchaser_email: Email de l'acheteur
            purchaser_phone: Téléphone de l'acheteur (optionnel)
            recipient_firstname: Prénom du bénéficiaire (optionnel)
            recipient_lastname: Nom du bénéficiaire (optionnel)
            recipient_email: Email du bénéficiaire (optionnel)
            personal_message: Message personnel (optionnel)
            validity_months: Durée de validité en mois
            
        Returns:
            Le bon cadeau créé
        """
        voucher_number = self.generate_voucher_number()
        expires_at = date.today() + timedelta(days=validity_months * 30)
        
        gift_voucher = GiftVoucher(
            voucher_number=voucher_number,
            amount_cents=amount_cents,
            service_id=service_id,
            status=GiftVoucherStatus.VALID,
            created_at=datetime.now(),
            expires_at=expires_at,
            purchaser_firstname=purchaser_firstname,
            purchaser_name=purchaser_name,
            purchaser_email=purchaser_email,
            purchaser_phone=purchaser_phone,
            recipient_firstname=recipient_firstname,
            recipient_lastname=recipient_lastname,
            recipient_email=recipient_email,
            personal_message=personal_message,
            payment_status="pending"
        )
        
        self.db.add(gift_voucher)
        self.db.commit()
        self.db.refresh(gift_voucher)
        
        return gift_voucher
    
    def get_voucher_by_id(self, voucher_id: int) -> Optional[GiftVoucher]:
        """
        Récupère un bon cadeau par son ID
        """
        return self.db.query(GiftVoucher).filter(GiftVoucher.id == voucher_id).first()

    def get_voucher_by_number(self, voucher_number: str) -> Optional[GiftVoucher]:
        """
        Récupère un bon cadeau par son numéro
        
        Args:
            voucher_number: Numéro du bon cadeau
            
        Returns:
            Le bon cadeau ou None si non trouvé
        """
        return self.db.query(GiftVoucher).filter(
            GiftVoucher.voucher_number == voucher_number.upper()
        ).first()
    
    def get_voucher_with_service(self, voucher_number: str) -> dict:
        """
        Récupère un bon cadeau avec les informations du service associé
        
        Args:
            voucher_number: Numéro du bon cadeau
            
        Returns:
            Dictionnaire avec le bon cadeau et le service, ou None si non trouvé
        """
        voucher = self.db.query(GiftVoucher).filter(
            GiftVoucher.voucher_number == voucher_number.upper()
        ).first()
        
        if not voucher:
            return {
                "found": False,
                "error": "Bon cadeau non trouvé"
            }
        
        # Récupérer le service associé
        service = None
        if voucher.service_id:
            service = self.db.query(Service).filter(Service.id == voucher.service_id).first()
        
        return {
            "found": True,
            "voucher": voucher,
            "service": service,
            "is_valid": voucher.status == GiftVoucherStatus.VALID and voucher.expires_at >= date.today() and voucher.payment_status == "paid"
        }
    
    def validate_voucher(self, voucher_number: str, service_id: Optional[int] = None) -> dict:
        """
        Valide un bon cadeau pour utilisation
        
        Args:
            voucher_number: Numéro du bon cadeau
            service_id: ID du service pour lequel on veut utiliser le bon (optionnel)
            
        Returns:
            Dictionnaire avec les informations de validation
        """
        voucher = self.get_voucher_by_number(voucher_number)
        
        if not voucher:
            return {
                "valid": False,
                "error": "Bon cadeau non trouvé",
                "voucher": None
            }
        
        # Vérifier le statut
        if voucher.status == GiftVoucherStatus.USED:
            return {
                "valid": False,
                "error": "Bon cadeau déjà utilisé",
                "voucher": voucher,
                "used_at": voucher.used_at
            }
        
        if voucher.status == GiftVoucherStatus.EXPIRED:
            return {
                "valid": False,
                "error": "Bon cadeau expiré",
                "voucher": voucher,
                "expires_at": voucher.expires_at
            }
        
        # Vérifier la date d'expiration
        if voucher.expires_at < date.today():
            # Marquer comme expiré
            voucher.status = GiftVoucherStatus.EXPIRED
            self.db.commit()
            
            return {
                "valid": False,
                "error": "Bon cadeau expiré",
                "voucher": voucher,
                "expires_at": voucher.expires_at
            }
        
        # Vérifier le paiement
        if voucher.payment_status != "paid":
            return {
                "valid": False,
                "error": "Bon cadeau non payé",
                "voucher": voucher,
                "payment_status": voucher.payment_status
            }
        
        # Vérifier la correspondance du service si spécifié
        if service_id is not None and voucher.service_id != service_id:
            return {
                "valid": False,
                "error": "Ce bon cadeau n'est pas valable pour ce service",
                "voucher": voucher,
                "voucher_service_id": voucher.service_id,
                "requested_service_id": service_id
            }
        
        return {
            "valid": True,
            "voucher": voucher,
            "amount_cents": voucher.amount_cents,
            "expires_at": voucher.expires_at,
            "service_id": voucher.service_id
        }
    
    def use_voucher(self, voucher_number: str, booking_id: int) -> dict:
        """
        Utilise un bon cadeau pour une réservation
        
        Args:
            voucher_number: Numéro du bon cadeau
            booking_id: ID de la réservation
            
        Returns:
            Dictionnaire avec le résultat de l'utilisation
        """
        validation = self.validate_voucher(voucher_number)
        
        if not validation["valid"]:
            return validation
        
        voucher = validation["voucher"]

        # Vérifier si le bon est déjà associé à une réservation
        if voucher.booking_id is not None:
            return {
                "valid": False,
                "error": "Bon cadeau déjà réservé pour une autre séance",
                "voucher": voucher
            }
        
        # Marquer comme utilisé
        voucher.status = GiftVoucherStatus.USED
        voucher.used_at = datetime.now()
        voucher.booking_id = booking_id
        
        self.db.commit()
        
        return {
            "success": True,
            "voucher": voucher,
            "amount_cents": voucher.amount_cents,
            "used_at": voucher.used_at
        }
    
    def mark_voucher_as_paid(self, voucher_id: int, stripe_payment_intent_id: str) -> GiftVoucher:
        """
        Marque un bon cadeau comme payé
        
        Args:
            voucher_id: ID du bon cadeau
            stripe_payment_intent_id: ID du paiement Stripe
        
        Returns:
            Le bon cadeau mis à jour
        """
        voucher = self.db.query(GiftVoucher).filter(GiftVoucher.id == voucher_id).first()
        
        if voucher:
            voucher.payment_status = "paid"
            voucher.stripe_payment_intent_id = stripe_payment_intent_id
            self.db.commit()
            self.db.refresh(voucher)
        
        return voucher

    def send_voucher_delivery_email(
        self,
        voucher: GiftVoucher,
        download_link: Optional[str] = None,
        pdf_bytes: Optional[bytes] = None,
    ) -> None:
        """Envoie le bon cadeau par email au(x) destinataire(s)."""

        if not voucher:
            raise ValueError("Voucher instance is required")

        if pdf_bytes is None:
            pdf_bytes = generate_voucher_pdf(voucher)

        subject, html_body, text_body = email_templates.voucher_delivery_email(voucher, download_link)

        purchaser_email = voucher.purchaser_email
        if not purchaser_email:
            raise EmailServiceError("No purchaser email configured for voucher delivery")

        attachment = EmailAttachment(
            filename=f"bon-cadeau-{voucher.voucher_number}.pdf",
            content=pdf_bytes,
            mimetype="application/pdf",
        )

        email_service.send_email(
            to=[purchaser_email],
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            attachments=[attachment],
        )
    
    def get_expiring_vouchers(self, days_before_expiry: int = 30) -> List[GiftVoucher]:
        """
        Récupère les bons cadeaux qui expirent bientôt
        
        Args:
            days_before_expiry: Nombre de jours avant expiration
            
        Returns:
            Liste des bons cadeaux qui expirent bientôt
        """
        expiry_threshold = date.today() + timedelta(days=days_before_expiry)
        
        return self.db.query(GiftVoucher).filter(
            and_(
                GiftVoucher.status == GiftVoucherStatus.VALID,
                GiftVoucher.expires_at <= expiry_threshold,
                GiftVoucher.payment_status == "paid"
            )
        ).all()
    
    def expire_old_vouchers(self) -> int:
        """
        Marque comme expirés tous les bons cadeaux dont la date est dépassée
        
        Returns:
            Nombre de bons expirés
        """
        expired_vouchers = self.db.query(GiftVoucher).filter(
            and_(
                GiftVoucher.status == GiftVoucherStatus.VALID,
                GiftVoucher.expires_at < date.today()
            )
        ).all()
        
        count = 0
        for voucher in expired_vouchers:
            voucher.status = GiftVoucherStatus.EXPIRED
            count += 1
        
        if count > 0:
            self.db.commit()
        
        return count
    
    def get_voucher_statistics(self) -> dict:
        """
        Retourne des statistiques sur les bons cadeaux
        
        Returns:
            Dictionnaire avec les statistiques
        """
        total_vouchers = self.db.query(GiftVoucher).count()
        valid_vouchers = self.db.query(GiftVoucher).filter(
            GiftVoucher.status == GiftVoucherStatus.VALID
        ).count()
        used_vouchers = self.db.query(GiftVoucher).filter(
            GiftVoucher.status == GiftVoucherStatus.USED
        ).count()
        expired_vouchers = self.db.query(GiftVoucher).filter(
            GiftVoucher.status == GiftVoucherStatus.EXPIRED
        ).count()
        
        # Montant total des bons valides
        valid_amount = self.db.query(GiftVoucher).filter(
            and_(
                GiftVoucher.status == GiftVoucherStatus.VALID,
                GiftVoucher.payment_status == "paid"
            )
        ).with_entities(GiftVoucher.amount_cents).all()
        
        total_valid_amount = sum(amount[0] for amount in valid_amount) if valid_amount else 0
        
        # Montant total utilisé
        used_amount = self.db.query(GiftVoucher).filter(
            GiftVoucher.status == GiftVoucherStatus.USED
        ).with_entities(GiftVoucher.amount_cents).all()
        
        total_used_amount = sum(amount[0] for amount in used_amount) if used_amount else 0
        
        return {
            "total_vouchers": total_vouchers,
            "valid_vouchers": valid_vouchers,
            "used_vouchers": used_vouchers,
            "expired_vouchers": expired_vouchers,
            "total_valid_amount_cents": total_valid_amount,
            "total_used_amount_cents": total_used_amount,
            "conversion_rate": (used_vouchers / total_vouchers * 100) if total_vouchers > 0 else 0
        }
