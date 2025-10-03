from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session
from typing import Optional, Literal, List
import stripe
import json

from app.core.database import get_db
from app.core.config import settings
from app.models import Booking, GiftVoucher, BookingStatus, GiftVoucherStatus
from app.services.gift_voucher_service import GiftVoucherService
from app.services.email_service import email_service, EmailServiceError, EmailAttachment
from app.services import email_templates
from app.services.voucher_pdf import generate_voucher_pdf
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/payments", tags=["payments"])

stripe.api_key = settings.stripe_secret_key

@router.get("/intent/{payment_intent_id}")
async def get_payment_intent(payment_intent_id: str):
    """
    Récupère les détails d'un PaymentIntent depuis Stripe.
    """
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=500, detail="Stripe n'est pas configuré côté serveur")
    try:
        payment_intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        return {
            "id": payment_intent.id,
            "status": payment_intent.status,
            "amount": payment_intent.amount,
            "currency": payment_intent.currency,
            "metadata": payment_intent.metadata,
        }
    except stripe.error.InvalidRequestError:
        raise HTTPException(status_code=404, detail="Payment Intent non trouvé")
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/create-intent")
async def create_payment_intent(
    payload: dict,
    db: Session = Depends(get_db)
):
    """
    Crée un PaymentIntent Stripe pour une réservation ou un bon cadeau.
    Body attendu:
    {
      "type": "booking" | "voucher",
      "booking_id"?: number,
      "voucher_id"?: number,
      "amount_cents"?: number,
      "customer_email"?: string,
      "description"?: string
    }
    """
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=500, detail="Stripe n'est pas configuré côté serveur")

    p_type: Optional[str] = payload.get("type")
    booking_id: Optional[int] = payload.get("booking_id")
    voucher_id: Optional[int] = payload.get("voucher_id")
    amount_cents: Optional[int] = payload.get("amount_cents")
    customer_email: Optional[str] = payload.get("customer_email")
    description: Optional[str] = payload.get("description")

    if p_type not in ("booking", "voucher"):
        raise HTTPException(status_code=400, detail="type invalide")

    # Récupérer l'objet lié (réservation/bon) si fourni, pour enrichir description et metadata
    booking_obj = None
    voucher_obj = None
    if p_type == "booking":
        if not booking_id:
            raise HTTPException(status_code=400, detail="booking_id requis")
        booking_obj = db.query(Booking).filter(Booking.id == booking_id).first()
        if not booking_obj:
            raise HTTPException(status_code=404, detail="Réservation introuvable")
    elif p_type == "voucher":
        if not voucher_id:
            raise HTTPException(status_code=400, detail="voucher_id requis")
        voucher_obj = db.query(GiftVoucher).filter(GiftVoucher.id == voucher_id).first()
        if not voucher_obj:
            raise HTTPException(status_code=404, detail="Bon cadeau introuvable")

    # Si le montant n'est pas fourni, le récupérer depuis la base
    if amount_cents is None:
        if p_type == "booking":
            if not booking_obj or not booking_obj.service or booking_obj.service.price is None:
                raise HTTPException(status_code=404, detail="Réservation ou prix du service introuvable")
            amount_cents = int(booking_obj.service.price)
            if not customer_email:
                customer_email = booking_obj.customer_email
        else:
            if not voucher_obj:
                raise HTTPException(status_code=404, detail="Bon cadeau introuvable")
            amount_cents = int(voucher_obj.amount_cents)
            if not customer_email:
                customer_email = voucher_obj.purchaser_email

    # Construire une description riche si absente
    if not description:
        if p_type == "booking" and booking_obj:
            service_name = booking_obj.service.name if getattr(booking_obj, "service", None) else "Service"
            date_str = booking_obj.start_datetime.strftime("%Y-%m-%d %H:%M") if getattr(booking_obj, "start_datetime", None) else ""
            customer_name = booking_obj.customer_name or "Client"
            description = f"DOUXCEMOMAN - Réservation #{booking_obj.id} — {service_name}"
        elif p_type == "voucher" and voucher_obj:
            service_name = voucher_obj.service.name if getattr(voucher_obj, "service", None) else "Montant libre"
            buyer_name = (voucher_obj.purchaser_firstname or "").strip()
            if voucher_obj.purchaser_name:
                buyer_name = (buyer_name + " " + voucher_obj.purchaser_name).strip()
            description = f"DOUXCEMOMAN - Bon cadeau {voucher_obj.voucher_number} — {service_name}"

    try:
        # Construire des metadata détaillées
        metadata = {
            "type": p_type,
            "booking_id": str(booking_id) if booking_id else None,
            "voucher_id": str(voucher_id) if voucher_id else None,
            "amount_cents": str(amount_cents) if amount_cents is not None else None,
        }
        if booking_obj:
            metadata.update({
                "service_id": str(booking_obj.service_id) if getattr(booking_obj, "service_id", None) else None,
                "service_name": booking_obj.service.name if getattr(booking_obj, "service", None) else None,
                "start_datetime": booking_obj.start_datetime.isoformat() if getattr(booking_obj, "start_datetime", None) else None,
                "customer_name": booking_obj.customer_name or None,
                "customer_email": booking_obj.customer_email or None,
            })
        if voucher_obj:
            metadata.update({
                "voucher_number": voucher_obj.voucher_number,
                "service_id": str(voucher_obj.service_id) if getattr(voucher_obj, "service_id", None) else None,
                "service_name": voucher_obj.service.name if getattr(voucher_obj, "service", None) else None,
                "purchaser_name": ((voucher_obj.purchaser_firstname or "").strip() + (" " + voucher_obj.purchaser_name if voucher_obj.purchaser_name else "")).strip() or None,
                "purchaser_email": voucher_obj.purchaser_email or None,
            })
        # Retirer les valeurs None pour garder des metadata propres
        metadata = {k: v for k, v in metadata.items() if v is not None}

        intent = stripe.PaymentIntent.create(
            amount=amount_cents,
            currency="eur",
            automatic_payment_methods={"enabled": True},
            receipt_email=customer_email,
            description=description,
            metadata=metadata,
        )

        # Sauvegarder l'ID du PaymentIntent côté base
        if p_type == "booking" and booking_id:
            db_booking = db.query(Booking).filter(Booking.id == booking_id).first()
            if db_booking:
                db_booking.stripe_payment_intent_id = intent.id
                db_booking.payment_status = "pending"
                db.commit()
        elif p_type == "voucher" and voucher_id:
            db_voucher = db.query(GiftVoucher).filter(GiftVoucher.id == voucher_id).first()
            if db_voucher:
                db_voucher.stripe_payment_intent_id = intent.id
                db_voucher.payment_status = "pending"
                db.commit()

        return {"client_secret": intent.client_secret, "payment_intent_id": intent.id}

    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Webhook Stripe pour marquer les paiements comme réussis/échoués.
    Configurez STRIPE_WEBHOOK_SECRET dans l'environnement de prod.
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    webhook_secret = settings.stripe_webhook_secret

    try:
        if webhook_secret:
            event = stripe.Webhook.construct_event(
                payload=payload, sig_header=sig_header, secret=webhook_secret
            )
        else:
            # Non vérifié (dev only)
            event = json.loads(payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook error: {str(e)}")

    def _send_email_safe(
        subject: str,
        html_body: str,
        text_body: str,
        recipients: List[str],
        attachments: Optional[List[EmailAttachment]] = None,
    ) -> None:
        if not recipients:
            return
        try:
            email_service.send_email(
                to=recipients,
                subject=subject,
                html_body=html_body,
                text_body=text_body,
                attachments=attachments,
            )
        except EmailServiceError as email_exc:
            # Do not fail the webhook because of email issues, just log
            import logging

            logging.getLogger(__name__).error("Email sending failed: %s", email_exc)

    if event["type"] == "payment_intent.succeeded":
        payment_intent = event["data"]["object"]
        intent_id = payment_intent["id"]
        amount = int(payment_intent.get("amount_received") or payment_intent.get("amount"))
        metadata = payment_intent.get("metadata", {}) or {}
        p_type = metadata.get("type")
        if p_type == "booking":
            booking = db.query(Booking).filter(Booking.stripe_payment_intent_id == intent_id).first()
            if booking:
                booking.payment_status = "paid"
                booking.amount_paid_cents = amount
                booking.status = BookingStatus.CONFIRMED  # Confirmer la réservation
                db.commit()
                
                # Créer une notification pour la nouvelle réservation
                try:
                    NotificationService.create_new_booking_notification(db, booking)
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).error(f"Erreur création notification: {e}")
                
                subject, html_body, text_body = email_templates.booking_payment_success_email(booking)
                _send_email_safe(subject, html_body, text_body, [booking.customer_email])
        elif p_type == "voucher":
            voucher = db.query(GiftVoucher).filter(GiftVoucher.stripe_payment_intent_id == intent_id).first()
            if voucher:
                voucher.payment_status = "paid"
                voucher.status = GiftVoucherStatus.VALID
                db.commit()
                
                # Créer une notification pour le nouveau bon cadeau
                try:
                    NotificationService.create_new_voucher_notification(db, voucher)
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).error(f"Erreur création notification bon cadeau: {e}")
                
                pdf_bytes = generate_voucher_pdf(voucher)
                subject, html_body, text_body = email_templates.voucher_payment_success_email(voucher)
                recipients = [voucher.purchaser_email]
                attachment = EmailAttachment(
                    filename=f"bon-cadeau-{voucher.voucher_number}.pdf",
                    content=pdf_bytes,
                    mimetype="application/pdf",
                )
                _send_email_safe(subject, html_body, text_body, recipients, attachments=[attachment])

        return {"received": True}

    if event["type"] == "payment_intent.payment_failed":
        payment_intent = event["data"]["object"]
        intent_id = payment_intent["id"]
        metadata = payment_intent.get("metadata", {}) or {}
        p_type = metadata.get("type")
        if p_type == "booking":
            booking = db.query(Booking).filter(Booking.stripe_payment_intent_id == intent_id).first()
            if booking:
                booking.payment_status = "failed"
                booking.status = BookingStatus.CANCELED
                db.commit()
                
                # Créer une notification pour le paiement échoué
                try:
                    NotificationService.create_payment_failed_notification(db, booking)
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).error(f"Erreur création notification: {e}")
                
                subject, html_body, text_body = email_templates.booking_payment_failed_email(booking)
                _send_email_safe(subject, html_body, text_body, [booking.customer_email])
        elif p_type == "voucher":
            voucher = db.query(GiftVoucher).filter(GiftVoucher.stripe_payment_intent_id == intent_id).first()
            if voucher:
                voucher.payment_status = "failed"
                voucher.status = GiftVoucherStatus.EXPIRED
                db.commit()
                
                # Créer une notification pour le bon cadeau échoué
                try:
                    NotificationService.create_voucher_payment_failed_notification(db, voucher)
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).error(f"Erreur création notification: {e}")
                
                subject, html_body, text_body = email_templates.voucher_payment_failed_email(voucher)
                recipients = [voucher.purchaser_email]
                _send_email_safe(subject, html_body, text_body, recipients)
        return {"received": True}
    
    # ⚠️ CAS CRITIQUE : Paiement annulé (peut-être après validation)
    if event["type"] == "payment_intent.canceled":
        payment_intent = event["data"]["object"]
        intent_id = payment_intent["id"]
        metadata = payment_intent.get("metadata", {}) or {}
        p_type = metadata.get("type")
        cancellation_reason = payment_intent.get("cancellation_reason", "Non spécifiée")
        
        if p_type == "booking":
            booking = db.query(Booking).filter(Booking.stripe_payment_intent_id == intent_id).first()
            if booking:
                # IMPORTANT : Détecter si le paiement était précédemment validé
                was_paid = booking.payment_status == "paid"
                
                # Mettre à jour le statut
                booking.payment_status = "canceled"
                booking.status = BookingStatus.CANCELED
                db.commit()
                
                # Créer la notification appropriée
                try:
                    if was_paid:
                        # 🚨 CRITIQUE : Paiement annulé APRÈS validation
                        NotificationService.create_payment_reversed_notification(
                            db=db,
                            booking=booking,
                            reason=f"Stripe cancellation: {cancellation_reason}"
                        )
                        import logging
                        logging.getLogger(__name__).critical(
                            f"⚠️ PAIEMENT ANNULÉ APRÈS VALIDATION - Booking #{booking.id} - Raison: {cancellation_reason}"
                        )
                    else:
                        # Paiement annulé avant validation (moins critique)
                        NotificationService.create_booking_canceled_notification(
                            db=db,
                            booking=booking,
                            reason=f"Paiement annulé par Stripe: {cancellation_reason}"
                        )
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).error(f"Erreur création notification: {e}")
                
                # Envoyer email au client
                subject, html_body, text_body = email_templates.booking_payment_failed_email(booking)
                _send_email_safe(subject, html_body, text_body, [booking.customer_email])
        
        elif p_type == "voucher":
            voucher = db.query(GiftVoucher).filter(GiftVoucher.stripe_payment_intent_id == intent_id).first()
            if voucher:
                voucher.payment_status = "canceled"
                voucher.status = GiftVoucherStatus.EXPIRED
                db.commit()
                
                # Notification pour bon cadeau annulé
                try:
                    NotificationService.create_voucher_payment_failed_notification(db, voucher)
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).error(f"Erreur création notification: {e}")
                
                subject, html_body, text_body = email_templates.voucher_payment_failed_email(voucher)
                recipients = [voucher.purchaser_email]
                _send_email_safe(subject, html_body, text_body, recipients)
        
        return {"received": True}
    
    # 🚨 CAS CRITIQUE : Remboursement (charge.refunded)
    # C'est le vrai cas de révocation après validation en production
    if event["type"] == "charge.refunded":
        charge = event["data"]["object"]
        payment_intent_id = charge.get("payment_intent")
        refund_reason = charge.get("refund_reason") or "Non spécifiée"
        amount_refunded = charge.get("amount_refunded", 0)
        
        if not payment_intent_id:
            return {"status": "ignored", "reason": "No payment_intent in charge"}
        
        # Chercher la réservation ou le bon cadeau associé
        booking = db.query(Booking).filter(Booking.stripe_payment_intent_id == payment_intent_id).first()
        voucher = db.query(GiftVoucher).filter(GiftVoucher.stripe_payment_intent_id == payment_intent_id).first()
        
        if booking:
            # 🚨 CRITIQUE : Remboursement d'une réservation payée
            was_paid = booking.payment_status == "paid"
            
            # Annuler la réservation et libérer le créneau
            booking.payment_status = "refunded"
            booking.status = BookingStatus.CANCELED
            db.commit()
            
            # Créer notification CRITICAL
            try:
                if was_paid:
                    NotificationService.create_payment_reversed_notification(
                        db=db,
                        booking=booking,
                        reason=f"Remboursement Stripe: {refund_reason} ({amount_refunded/100:.2f}€)"
                    )
                    import logging
                    logging.getLogger(__name__).critical(
                        f"🚨 REMBOURSEMENT APRÈS VALIDATION - Booking #{booking.id} - "
                        f"Montant: {amount_refunded/100:.2f}€ - Raison: {refund_reason}"
                    )
                else:
                    NotificationService.create_booking_canceled_notification(
                        db=db,
                        booking=booking,
                        reason=f"Remboursement: {refund_reason}"
                    )
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"Erreur création notification remboursement: {e}")
            
            # Envoyer email au client
            subject, html_body, text_body = email_templates.booking_payment_failed_email(booking)
            _send_email_safe(subject, html_body, text_body, [booking.customer_email])
            
            # 🚨 ALERTE ADMIN : Email d'urgence pour remboursement après validation
            if was_paid:
                admin_subject = f"🚨 URGENT - Remboursement après validation - Réservation #{booking.id}"
                service_name = booking.service.name if booking.service else "Service inconnu"
                date_str = booking.start_datetime.strftime('%d/%m/%Y à %H:%M') if booking.start_datetime else "Date inconnue"
                
                admin_html = f"""
                <div style="background: #fee2e2; border: 1px solid #dc2626; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <h2 style="color: #dc2626; margin: 0 0 15px 0;">🚨 ALERTE CRITIQUE - REMBOURSEMENT</h2>
                    <p><strong>Une réservation PAYÉE et CONFIRMÉE vient d'être remboursée !</strong></p>
                    
                    <div style="background: white; padding: 15px; border-radius: 4px; margin: 15px 0;">
                        <h3 style="margin: 0 0 10px 0;">Détails de la réservation :</h3>
                        <ul style="margin: 0; padding-left: 20px;">
                            <li><strong>Réservation :</strong> #{booking.id}</li>
                            <li><strong>Service :</strong> {service_name}</li>
                            <li><strong>Client :</strong> {booking.customer_name} ({booking.customer_email})</li>
                            <li><strong>Date/Heure :</strong> {date_str}</li>
                            <li><strong>Montant remboursé :</strong> {amount_refunded/100:.2f}€</li>
                            <li><strong>Raison :</strong> {refund_reason}</li>
                            <li><strong>PaymentIntent :</strong> {payment_intent_id}</li>
                        </ul>
                    </div>
                    
                    <div style="background: #fef3c7; border: 1px solid #f59e0b; padding: 10px; border-radius: 4px; margin: 15px 0;">
                        <p style="margin: 0;"><strong>⚠️ Actions requises :</strong></p>
                        <ul style="margin: 5px 0 0 0; padding-left: 20px;">
                            <li>Contacter le client pour comprendre la raison</li>
                            <li>Vérifier si le créneau peut être re-proposé</li>
                            <li>Analyser si c'est une contestation bancaire</li>
                            <li>Le créneau a été automatiquement libéré</li>
                        </ul>
                    </div>
                    
                    <p style="margin: 15px 0 0 0; font-size: 12px; color: #666;">
                        Notification automatique - Système DouxCeMoman
                    </p>
                </div>
                """
                
                admin_text = f"""
🚨 ALERTE CRITIQUE - REMBOURSEMENT

Une réservation PAYÉE et CONFIRMÉE vient d'être remboursée !

Détails :
- Réservation : #{booking.id}
- Service : {service_name}
- Client : {booking.customer_name} ({booking.customer_email})
- Date/Heure : {date_str}
- Montant remboursé : {amount_refunded/100:.2f}€
- Raison : {refund_reason}
- PaymentIntent : {payment_intent_id}

⚠️ Actions requises :
- Contacter le client pour comprendre la raison
- Vérifier si le créneau peut être re-proposé
- Analyser si c'est une contestation bancaire
- Le créneau a été automatiquement libéré

Notification automatique - Système DouxCeMoman
                """
                
                # Envoyer l'alerte admin
                _send_email_safe(admin_subject, admin_html, admin_text, ["contact@douxcemoman.fr"])
            
            return {"received": True, "booking_id": booking.id, "status": "refunded"}
        
        elif voucher:
            # Remboursement d'un bon cadeau
            voucher.payment_status = "refunded"
            voucher.status = GiftVoucherStatus.EXPIRED
            db.commit()
            
            try:
                NotificationService.create_voucher_payment_failed_notification(db, voucher)
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"Erreur création notification: {e}")
            
            subject, html_body, text_body = email_templates.voucher_payment_failed_email(voucher)
            _send_email_safe(subject, html_body, text_body, [voucher.purchaser_email])
            
            return {"received": True, "voucher_id": voucher.id, "status": "refunded"}
        
        return {"status": "ignored", "reason": "No booking or voucher found"}

    return {"status": "ignored"}


# -------- Backoffice supervision endpoints --------
@router.get("/overview")
async def payments_overview(
    p_type: Optional[Literal["booking", "voucher", "all"]] = Query("all"),
    status: Optional[str] = Query(None, description="Filtrer par statut local: pending|paid|failed"),
    q: Optional[str] = Query(None, description="Recherche texte: client/voucher/service/email"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    include_stripe: bool = Query(False, description="Inclure statut Stripe en live (peut être lent)"),
    db: Session = Depends(get_db),
):
    # Helper to match search query
    def match_q(*values: Optional[str]) -> bool:
        if not q:
            return True
        test = q.lower()
        for v in values:
            if v and test in str(v).lower():
                return True
        return False
    
    # Récupérer TOUS les items pour le comptage total (sans limit/offset)
    if p_type in ("all", "booking"):
        bookings_q = db.query(Booking)
        if status:
            bookings_q = bookings_q.filter(Booking.payment_status == status)
        total_bookings = bookings_q.count()
        # Pour la pagination, récupérer tous les bookings si recherche, sinon utiliser limit/offset
        if q:
            all_bookings = bookings_q.order_by(Booking.created_at.desc()).all()
        else:
            all_bookings = bookings_q.order_by(Booking.created_at.desc()).offset(offset).limit(limit).all()
    else:
        all_bookings = []
        total_bookings = 0

    if p_type in ("all", "voucher"):
        vouchers_q = db.query(GiftVoucher)
        if status:
            vouchers_q = vouchers_q.filter(GiftVoucher.payment_status == status)
        total_vouchers = vouchers_q.count()
        # Pour la pagination, récupérer tous les vouchers si recherche, sinon utiliser limit/offset
        if q:
            all_vouchers = vouchers_q.order_by(GiftVoucher.created_at.desc()).all()
        else:
            all_vouchers = vouchers_q.order_by(GiftVoucher.created_at.desc()).offset(offset).limit(limit).all()
    else:
        all_vouchers = []
        total_vouchers = 0

    items: List[dict] = []

    for b in all_bookings:
        service_name = b.service.name if getattr(b, "service", None) else None
        item = {
            "id": f"booking-{b.id}",
            "entity_id": b.id,
            "type": "booking",
            "local_status": b.payment_status,
            "amount_cents": (b.amount_paid_cents or (b.service.price if getattr(b, "service", None) and b.service.price is not None else None)),
            "service_name": service_name,
            "customer_name": b.customer_name,
            "customer_email": b.customer_email,
            "created_at": b.created_at.isoformat() if getattr(b, "created_at", None) else None,
            "stripe_payment_intent_id": b.stripe_payment_intent_id,
        }
        if match_q(item["customer_name"], item["customer_email"], item["service_name"], str(b.id)):
            if include_stripe and b.stripe_payment_intent_id and settings.stripe_secret_key:
                try:
                    pi = stripe.PaymentIntent.retrieve(b.stripe_payment_intent_id)
                    item.update({
                        "stripe_status": pi.get("status"),
                        "stripe_amount": pi.get("amount"),
                        "stripe_currency": pi.get("currency"),
                        "stripe_description": pi.get("description"),
                        "stripe_created": pi.get("created"),
                    })
                except Exception as e:
                    item.update({"stripe_error": str(e)})
            items.append(item)

    for v in all_vouchers:
        service_name = v.service.name if getattr(v, "service", None) else None
        buyer_name = ((v.purchaser_firstname or "").strip() + (" " + v.purchaser_name if v.purchaser_name else "")).strip() or None
        item = {
            "id": f"voucher-{v.id}",
            "entity_id": v.id,
            "type": "voucher",
            "local_status": v.payment_status,
            "amount_cents": v.amount_cents,
            "service_name": service_name,
            "customer_name": buyer_name,
            "customer_email": v.purchaser_email,
            "voucher_number": v.voucher_number,
            "created_at": v.created_at.isoformat() if getattr(v, "created_at", None) else None,
            "stripe_payment_intent_id": v.stripe_payment_intent_id,
        }
        if match_q(item.get("customer_name"), item.get("customer_email"), item.get("service_name"), item.get("voucher_number")):
            if include_stripe and v.stripe_payment_intent_id and settings.stripe_secret_key:
                try:
                    pi = stripe.PaymentIntent.retrieve(v.stripe_payment_intent_id)
                    item.update({
                        "stripe_status": pi.get("status"),
                        "stripe_amount": pi.get("amount"),
                        "stripe_currency": pi.get("currency"),
                        "stripe_description": pi.get("description"),
                        "stripe_created": pi.get("created"),
                    })
                except Exception as e:
                    item.update({"stripe_error": str(e)})
            items.append(item)

    # Si recherche active, appliquer la pagination manuellement sur les items filtrés
    if q:
        total_filtered = len(items)
        items = items[offset:offset + limit]
    else:
        total_filtered = total_bookings + total_vouchers

    return {
        "total_bookings": total_bookings,
        "total_vouchers": total_vouchers,
        "count": total_filtered,
        "items": items,
    }


@router.get("/stripe/{payment_intent_id}")
async def stripe_payment_intent_details(payment_intent_id: str):
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=500, detail="Stripe n'est pas configuré côté serveur")
    try:
        pi = stripe.PaymentIntent.retrieve(payment_intent_id)
        return {
            "id": pi.get("id"),
            "status": pi.get("status"),
            "amount": pi.get("amount"),
            "currency": pi.get("currency"),
            "description": pi.get("description"),
            "metadata": pi.get("metadata"),
            "created": pi.get("created"),
            "charges": pi.get("charges", {}),
        }
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/cancel-intent/{payment_intent_id}")
async def cancel_payment_intent(payment_intent_id: str, db: Session = Depends(get_db)):
    """
    Annule un PaymentIntent Stripe et met à jour le statut local.
    """
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=500, detail="Stripe n'est pas configuré côté serveur")
    
    try:
        # Récupérer le PaymentIntent pour vérifier son statut
        pi = stripe.PaymentIntent.retrieve(payment_intent_id)
        
        # Annuler seulement si le statut le permet
        if pi.status in ["requires_payment_method", "requires_confirmation", "requires_action", "processing"]:
            canceled_pi = stripe.PaymentIntent.cancel(payment_intent_id)
            
            # Mettre à jour le statut local dans la base
            metadata = pi.get("metadata", {}) or {}
            p_type = metadata.get("type")
            
            if p_type == "booking":
                booking = db.query(Booking).filter(Booking.stripe_payment_intent_id == payment_intent_id).first()
                if booking:
                    booking.payment_status = "canceled"
                    db.commit()
            elif p_type == "voucher":
                voucher = db.query(GiftVoucher).filter(GiftVoucher.stripe_payment_intent_id == payment_intent_id).first()
                if voucher:
                    voucher.payment_status = "canceled"
                    db.commit()
            
            return {"status": "canceled", "payment_intent_id": payment_intent_id}
        else:
            return {"status": "not_cancelable", "current_status": pi.status, "payment_intent_id": payment_intent_id}
            
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/resync/{p_type}/{entity_id}")
async def resync_payment_status(p_type: Literal["booking", "voucher"], entity_id: int, db: Session = Depends(get_db)):
    if p_type == "booking":
        obj = db.query(Booking).filter(Booking.id == entity_id).first()
    else:
        obj = db.query(GiftVoucher).filter(GiftVoucher.id == entity_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Objet introuvable")
    if not obj.stripe_payment_intent_id:
        raise HTTPException(status_code=400, detail="Aucun PaymentIntent associé")
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=500, detail="Stripe n'est pas configuré côté serveur")

    try:
        pi = stripe.PaymentIntent.retrieve(obj.stripe_payment_intent_id)
        status = pi.get("status")
        amount = int(pi.get("amount")) if pi.get("amount") is not None else None
        if status == "succeeded":
            obj.payment_status = "paid"
            if hasattr(obj, "amount_paid_cents"):
                obj.amount_paid_cents = amount
        elif status in ("requires_payment_method", "canceled"):
            obj.payment_status = "failed"
        else:
            obj.payment_status = "pending"
        db.commit()
        return {"entity_id": entity_id, "type": p_type, "local_status": obj.payment_status, "stripe_status": status, "stripe_amount": amount}
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))
