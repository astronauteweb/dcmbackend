"""
Router pour la gestion des bons cadeaux
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from datetime import date
from typing import Optional, List

from app.core.database import get_db
from app.services.gift_voucher_service import GiftVoucherService
from app.models import GiftVoucherStatus
from app.schemas import GiftVoucherCreate as SchemaGiftVoucherCreate, GiftVoucherOut


router = APIRouter(prefix="/gift-vouchers", tags=["gift-vouchers"])


class GiftVoucherCreate(BaseModel):
    amount_cents: int
    service_id: int
    purchaser_name: str
    purchaser_email: EmailStr
    purchaser_phone: Optional[str] = None
    recipient_firstname: Optional[str] = None
    recipient_lastname: Optional[str] = None
    recipient_email: Optional[EmailStr] = None
    personal_message: Optional[str] = None
    validity_months: int = 12


class GiftVoucherResponse(BaseModel):
    id: int
    voucher_number: str
    amount_cents: int
    service_id: Optional[int] = None
    status: str
    created_at: str
    expires_at: str
    used_at: Optional[str] = None
    purchaser_name: str
    purchaser_email: str
    purchaser_phone: Optional[str] = None
    recipient_firstname: Optional[str] = None
    recipient_lastname: Optional[str] = None
    recipient_email: Optional[str] = None
    personal_message: Optional[str] = None
    payment_status: str
    stripe_payment_intent_id: Optional[str] = None
    booking_id: Optional[int] = None

    class Config:
        from_attributes = True


class VoucherValidation(BaseModel):
    valid: bool
    error: Optional[str] = None
    voucher: Optional[GiftVoucherResponse] = None
    amount_cents: Optional[int] = None
    expires_at: Optional[str] = None
    used_at: Optional[str] = None
    payment_status: Optional[str] = None


class VoucherUsage(BaseModel):
    success: Optional[bool] = None
    valid: Optional[bool] = None
    error: Optional[str] = None
    voucher: Optional[GiftVoucherResponse] = None
    amount_cents: Optional[int] = None
    used_at: Optional[str] = None


class VoucherUseRequest(BaseModel):
    booking_id: int


class VoucherStatistics(BaseModel):
    total_vouchers: int
    valid_vouchers: int
    used_vouchers: int
    expired_vouchers: int
    total_valid_amount_cents: int
    total_used_amount_cents: int
    conversion_rate: float


class ServiceInfo(BaseModel):
    id: int
    name: str
    price: Optional[int] = None
    duration_minutes: int
    category_name: Optional[str] = None

    class Config:
        from_attributes = True


class VoucherWithService(BaseModel):
    found: bool
    error: Optional[str] = None
    voucher: Optional[GiftVoucherResponse] = None
    service: Optional[ServiceInfo] = None
    is_valid: bool = False


@router.post("/", response_model=GiftVoucherOut)
def create_gift_voucher(
    voucher_data: SchemaGiftVoucherCreate,
    db: Session = Depends(get_db)
):
    """
    Crée un nouveau bon cadeau
    """
    try:
        gift_voucher_service = GiftVoucherService(db)
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=voucher_data.amount_cents,
            service_id=voucher_data.service_id,
            purchaser_firstname=voucher_data.purchaser_firstname,
            purchaser_name=voucher_data.purchaser_name,
            purchaser_email=voucher_data.purchaser_email,
            purchaser_phone=voucher_data.purchaser_phone,
            recipient_firstname=voucher_data.recipient_firstname,
            recipient_lastname=voucher_data.recipient_lastname,
            recipient_email=voucher_data.recipient_email,
            personal_message=voucher_data.personal_message,
            validity_months=voucher_data.validity_months
        )
        return voucher
    except Exception as e:
        # Retourner une erreur JSON claire pour éviter les erreurs de parsing côté frontend
        raise HTTPException(status_code=500, detail=f"Gift voucher creation failed: {str(e)}")


@router.get("/by-id/{voucher_id}", response_model=GiftVoucherOut)
def get_gift_voucher_by_id(
    voucher_id: int,
    db: Session = Depends(get_db)
):
    """
    Récupère un bon cadeau par son ID
    """
    gift_voucher_service = GiftVoucherService(db)
    voucher = gift_voucher_service.get_voucher_by_id(voucher_id)
    if not voucher:
        raise HTTPException(status_code=404, detail="Bon cadeau non trouvé")
    return voucher

@router.get("/{voucher_number}", response_model=GiftVoucherResponse)
def get_gift_voucher(
    voucher_number: str,
    db: Session = Depends(get_db)
):
    """
    Récupère un bon cadeau par son numéro
    """
    gift_voucher_service = GiftVoucherService(db)
    voucher = gift_voucher_service.get_voucher_by_number(voucher_number)
    
    if not voucher:
        raise HTTPException(status_code=404, detail="Bon cadeau non trouvé")
    
    return GiftVoucherResponse(
        id=voucher.id,
        voucher_number=voucher.voucher_number,
        amount_cents=voucher.amount_cents,
        status=voucher.status.value,
        created_at=voucher.created_at.isoformat(),
        expires_at=voucher.expires_at.isoformat(),
        used_at=voucher.used_at.isoformat() if voucher.used_at else None,
        purchaser_name=voucher.purchaser_name,
        purchaser_email=voucher.purchaser_email,
        purchaser_phone=voucher.purchaser_phone,
        recipient_firstname=voucher.recipient_firstname,
        recipient_lastname=voucher.recipient_lastname,
        recipient_email=voucher.recipient_email,
        personal_message=voucher.personal_message,
        payment_status=voucher.payment_status,
        stripe_payment_intent_id=voucher.stripe_payment_intent_id,
        booking_id=voucher.booking_id
    )


@router.get("/{voucher_number}/with-service", response_model=VoucherWithService)
def get_gift_voucher_with_service(
    voucher_number: str,
    db: Session = Depends(get_db)
):
    """
    Récupère un bon cadeau avec les informations du service associé
    """
    gift_voucher_service = GiftVoucherService(db)
    result = gift_voucher_service.get_voucher_with_service(voucher_number)
    
    if not result["found"]:
        return VoucherWithService(
            found=False,
            error=result["error"]
        )
    
    voucher = result["voucher"]
    service = result["service"]
    
    voucher_response = GiftVoucherResponse(
        id=voucher.id,
        voucher_number=voucher.voucher_number,
        amount_cents=voucher.amount_cents,
        service_id=voucher.service_id,
        status=voucher.status.value,
        created_at=voucher.created_at.isoformat(),
        expires_at=voucher.expires_at.isoformat(),
        used_at=voucher.used_at.isoformat() if voucher.used_at else None,
        purchaser_name=voucher.purchaser_name,
        purchaser_email=voucher.purchaser_email,
        purchaser_phone=voucher.purchaser_phone,
        recipient_firstname=voucher.recipient_firstname,
        recipient_lastname=voucher.recipient_lastname,
        recipient_email=voucher.recipient_email,
        personal_message=voucher.personal_message,
        payment_status=voucher.payment_status,
        stripe_payment_intent_id=voucher.stripe_payment_intent_id,
        booking_id=voucher.booking_id
    )
    
    service_response = None
    if service:
        service_response = ServiceInfo(
            id=service.id,
            name=service.name,
            price=service.price,
            duration_minutes=service.duration_minutes,
            category_name=service.category.name if service.category else None
        )
    
    return VoucherWithService(
        found=True,
        voucher=voucher_response,
        service=service_response,
        is_valid=result["is_valid"]
    )


@router.post("/{voucher_number}/validate", response_model=VoucherValidation)
def validate_gift_voucher(
    voucher_number: str,
    db: Session = Depends(get_db)
):
    """
    Valide un bon cadeau pour utilisation
    """
    gift_voucher_service = GiftVoucherService(db)
    validation = gift_voucher_service.validate_voucher(voucher_number)
    
    voucher_response = None
    if validation.get("voucher"):
        voucher = validation["voucher"]
        voucher_response = GiftVoucherResponse(
            id=voucher.id,
            voucher_number=voucher.voucher_number,
            amount_cents=voucher.amount_cents,
            status=voucher.status.value,
            created_at=voucher.created_at.isoformat(),
            expires_at=voucher.expires_at.isoformat(),
            used_at=voucher.used_at.isoformat() if voucher.used_at else None,
            purchaser_name=voucher.purchaser_name,
            purchaser_email=voucher.purchaser_email,
            purchaser_phone=voucher.purchaser_phone,
            recipient_firstname=voucher.recipient_firstname,
        recipient_lastname=voucher.recipient_lastname,
            recipient_email=voucher.recipient_email,
            personal_message=voucher.personal_message,
            payment_status=voucher.payment_status,
            stripe_payment_intent_id=voucher.stripe_payment_intent_id,
            booking_id=voucher.booking_id
        )
    
    return VoucherValidation(
        valid=validation["valid"],
        error=validation.get("error"),
        voucher=voucher_response,
        amount_cents=validation.get("amount_cents"),
        expires_at=validation.get("expires_at").isoformat() if validation.get("expires_at") else None,
        used_at=validation.get("used_at").isoformat() if validation.get("used_at") else None,
        payment_status=validation.get("payment_status")
    )


@router.post("/{voucher_number}/use", response_model=VoucherUsage)
def use_gift_voucher(
    voucher_number: str,
    request: VoucherUseRequest,
    db: Session = Depends(get_db)
):
    """
    Utilise un bon cadeau pour une réservation
    """
    gift_voucher_service = GiftVoucherService(db)
    result = gift_voucher_service.use_voucher(voucher_number, request.booking_id)
    
    voucher_response = None
    if result.get("voucher"):
        voucher = result["voucher"]
        voucher_response = GiftVoucherResponse(
            id=voucher.id,
            voucher_number=voucher.voucher_number,
            amount_cents=voucher.amount_cents,
            status=voucher.status.value,
            created_at=voucher.created_at.isoformat(),
            expires_at=voucher.expires_at.isoformat(),
            used_at=voucher.used_at.isoformat() if voucher.used_at else None,
            purchaser_name=voucher.purchaser_name,
            purchaser_email=voucher.purchaser_email,
            purchaser_phone=voucher.purchaser_phone,
            recipient_firstname=voucher.recipient_firstname,
        recipient_lastname=voucher.recipient_lastname,
            recipient_email=voucher.recipient_email,
            personal_message=voucher.personal_message,
            payment_status=voucher.payment_status,
            stripe_payment_intent_id=voucher.stripe_payment_intent_id,
            booking_id=voucher.booking_id
        )
    
    return VoucherUsage(
        success=result.get("success"),
        valid=result.get("valid"),
        error=result.get("error"),
        voucher=voucher_response,
        amount_cents=result.get("amount_cents"),
        used_at=result.get("used_at").isoformat() if result.get("used_at") else None
    )


@router.put("/{voucher_id}/mark-paid")
def mark_voucher_as_paid(
    voucher_id: int,
    stripe_payment_intent_id: str,
    db: Session = Depends(get_db)
):
    """
    Marque un bon cadeau comme payé
    """
    gift_voucher_service = GiftVoucherService(db)
    voucher = gift_voucher_service.mark_voucher_as_paid(voucher_id, stripe_payment_intent_id)
    
    if not voucher:
        raise HTTPException(status_code=404, detail="Bon cadeau non trouvé")
    
    return {
        "success": True,
        "voucher_id": voucher.id,
        "payment_status": voucher.payment_status,
        "stripe_payment_intent_id": voucher.stripe_payment_intent_id
    }


@router.get("/by-email/{email}")
def get_vouchers_by_email(
    email: str,
    db: Session = Depends(get_db)
):
    """
    Récupère tous les bons cadeaux associés à un email
    """
    gift_voucher_service = GiftVoucherService(db)
    vouchers = gift_voucher_service.get_vouchers_by_email(email)
    
    voucher_responses = []
    for voucher in vouchers:
        voucher_responses.append(GiftVoucherResponse(
            id=voucher.id,
            voucher_number=voucher.voucher_number,
            amount_cents=voucher.amount_cents,
            status=voucher.status.value,
            created_at=voucher.created_at.isoformat(),
            expires_at=voucher.expires_at.isoformat(),
            used_at=voucher.used_at.isoformat() if voucher.used_at else None,
            purchaser_name=voucher.purchaser_name,
            purchaser_email=voucher.purchaser_email,
            purchaser_phone=voucher.purchaser_phone,
            recipient_firstname=voucher.recipient_firstname,
        recipient_lastname=voucher.recipient_lastname,
            recipient_email=voucher.recipient_email,
            personal_message=voucher.personal_message,
            payment_status=voucher.payment_status,
            stripe_payment_intent_id=voucher.stripe_payment_intent_id,
            booking_id=voucher.booking_id
        ))
    
    return {
        "email": email,
        "vouchers": voucher_responses,
        "total_count": len(voucher_responses)
    }


@router.get("/expiring/soon")
def get_expiring_vouchers(
    days_before_expiry: int = Query(30, description="Nombre de jours avant expiration"),
    db: Session = Depends(get_db)
):
    """
    Récupère les bons cadeaux qui expirent bientôt
    """
    gift_voucher_service = GiftVoucherService(db)
    vouchers = gift_voucher_service.get_expiring_vouchers(days_before_expiry)
    
    voucher_responses = []
    for voucher in vouchers:
        voucher_responses.append(GiftVoucherResponse(
            id=voucher.id,
            voucher_number=voucher.voucher_number,
            amount_cents=voucher.amount_cents,
            status=voucher.status.value,
            created_at=voucher.created_at.isoformat(),
            expires_at=voucher.expires_at.isoformat(),
            used_at=voucher.used_at.isoformat() if voucher.used_at else None,
            purchaser_name=voucher.purchaser_name,
            purchaser_email=voucher.purchaser_email,
            purchaser_phone=voucher.purchaser_phone,
            recipient_firstname=voucher.recipient_firstname,
        recipient_lastname=voucher.recipient_lastname,
            recipient_email=voucher.recipient_email,
            personal_message=voucher.personal_message,
            payment_status=voucher.payment_status,
            stripe_payment_intent_id=voucher.stripe_payment_intent_id,
            booking_id=voucher.booking_id
        ))
    
    return {
        "days_before_expiry": days_before_expiry,
        "expiring_vouchers": voucher_responses,
        "count": len(voucher_responses)
    }


@router.post("/expire-old")
def expire_old_vouchers(db: Session = Depends(get_db)):
    """
    Marque comme expirés tous les bons cadeaux dont la date est dépassée
    """
    gift_voucher_service = GiftVoucherService(db)
    expired_count = gift_voucher_service.expire_old_vouchers()
    
    return {
        "success": True,
        "expired_count": expired_count,
        "message": f"{expired_count} bon(s) cadeau(x) marqué(s) comme expiré(s)"
    }


@router.get("/statistics/overview", response_model=VoucherStatistics)
def get_voucher_statistics(db: Session = Depends(get_db)):
    """
    Retourne des statistiques sur les bons cadeaux
    """
    gift_voucher_service = GiftVoucherService(db)
    stats = gift_voucher_service.get_voucher_statistics()
    
    return VoucherStatistics(**stats)


@router.get("/generate/number")
def generate_voucher_number(db: Session = Depends(get_db)):
    """
    Génère un nouveau numéro de bon cadeau unique (pour tests)
    """
    gift_voucher_service = GiftVoucherService(db)
    voucher_number = gift_voucher_service.generate_voucher_number()
    
    return {
        "voucher_number": voucher_number,
        "format": "XXXX-XXXX-XXXX"
    }
