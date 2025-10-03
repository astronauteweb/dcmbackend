from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Enum, Text, Date
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime, date
import enum

Base = declarative_base()

class BookingStatus(enum.Enum):
    CONFIRMED = "confirmed"
    CANCELED = "canceled"
    PENDING_HOLD = "pending_hold"

class AvailabilityType(enum.Enum):
    OPEN = "open"

class RoomType(enum.Enum):
    SPA_BATH_ROOM = "spa_bath_room"  # Salle 1: Spa bébé et Bain enveloppé (exclusifs)
    MASSAGE_ROOM = "massage_room"    # Salle 2: Table de massage

class StartupPeriodStatus(enum.Enum):
    ACTIVE = "active"      # Période de démarrage active (buffers 2h)
    INACTIVE = "inactive"  # Période normale (pas de buffers supplémentaires)

class NotificationType(enum.Enum):
    NEW_BOOKING = "new_booking"
    PAYMENT_FAILED = "payment_failed"
    PAYMENT_REVERSED = "payment_reversed"  # Paiement annulé après validation
    BOOKING_CANCELED = "booking_canceled"
    PAYMENT_PENDING_TIMEOUT = "payment_pending_timeout"

class NotificationPriority(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class Practitioner(Base):
    __tablename__ = "practitioners"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    calendar_color = Column(String, default="#3B82F6")  # Blue par défaut
    
    # Relations
    availabilities = relationship("Availability", back_populates="practitioner")
    time_offs = relationship("TimeOff", back_populates="practitioner")
    bookings = relationship("Booking", secondary="booking_practitioners", back_populates="practitioners")
    user_account = relationship("PractitionerUser", back_populates="practitioner", uselist=False)

    def __str__(self) -> str:
        return self.name or f"Practitioner #{self.id}"

    def __repr__(self) -> str:
        return self.__str__()

class ServiceCategory(Base):
    __tablename__ = "service_categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    slug = Column(String, nullable=False, unique=True)  # prenatal, postnatal, bebe, spa, pack
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    display_order = Column(Integer, default=0)
    
    # Relations
    services = relationship("Service", back_populates="category")

    def __str__(self) -> str:
        return self.name or f"Category #{self.id}"

    def __repr__(self) -> str:
        return self.__str__()

class Room(Base):
    __tablename__ = "rooms"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    room_type = Column(Enum(RoomType), nullable=False)
    capacity = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, default=True)
    description = Column(Text, nullable=True)
    
    # Relations
    bookings = relationship("Booking", back_populates="room")

    def __str__(self) -> str:
        return self.name or f"Room #{self.id}"

    def __repr__(self) -> str:
        return self.__str__()

class Service(Base):
    __tablename__ = "services"
    
    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("service_categories.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    detailed_description = Column(Text, nullable=True)  # Description détaillée
    benefits = Column(Text, nullable=True)  # Bénéfices (JSON ou texte séparé par des virgules)
    target_audience = Column(String, nullable=True)  # Public cible (ex: "De 5 kg à 18 mois")
    duration_minutes = Column(Integer, nullable=False)
    requires_practitioners = Column(Integer, nullable=False, default=1)  # 1 ou 2
    buffer_before_minutes = Column(Integer, default=0)
    buffer_after_minutes = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    price = Column(Integer, nullable=True)  # Prix en centimes
    service_type = Column(String, nullable=True)  # individual, duo, group
    sessions_count = Column(Integer, default=1)  # Pour les packs/cycles
    room_type_required = Column(Enum(RoomType), nullable=True)  # Type de salle requis
    
    # Relations
    category = relationship("ServiceCategory", back_populates="services")
    bookings = relationship("Booking", back_populates="service")
    gift_vouchers = relationship("GiftVoucher", back_populates="service")

    def __str__(self) -> str:
        return self.name or f"Service #{self.id}"

    def __repr__(self) -> str:
        return self.__str__()

class StartupPeriodConfig(Base):
    __tablename__ = "startup_period_config"
    
    id = Column(Integer, primary_key=True, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    target_duration_minutes = Column(Integer, nullable=False, default=120)  # 2 heures
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

class Availability(Base):
    __tablename__ = "availabilities"
    
    id = Column(Integer, primary_key=True, index=True)
    practitioner_id = Column(Integer, ForeignKey("practitioners.id"), nullable=False)
    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)
    type = Column(Enum(AvailabilityType), nullable=False, default=AvailabilityType.OPEN)
    
    # Relations
    practitioner = relationship("Practitioner", back_populates="availabilities")

class TimeOff(Base):
    __tablename__ = "time_offs"
    
    id = Column(Integer, primary_key=True, index=True)
    practitioner_id = Column(Integer, ForeignKey("practitioners.id"), nullable=False)
    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)
    reason = Column(String, nullable=True)
    
    # Relations
    practitioner = relationship("Practitioner", back_populates="time_offs")

class GiftVoucherStatus(enum.Enum):
    VALID = "valid"        # Bon valide et utilisable
    USED = "used"          # Bon utilisé
    EXPIRED = "expired"    # Bon expiré

class GiftVoucher(Base):
    __tablename__ = "gift_vouchers"
    
    id = Column(Integer, primary_key=True, index=True)
    voucher_number = Column(String, nullable=False, unique=True, index=True)  # Numéro unique
    amount_cents = Column(Integer, nullable=False)  # Montant en centimes
    status = Column(Enum(GiftVoucherStatus), nullable=False, default=GiftVoucherStatus.VALID)
    
    # Service spécifique pour lequel le bon cadeau est valable
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)
    
    # Dates de validité
    created_at = Column(DateTime, nullable=False)
    expires_at = Column(Date, nullable=False)  # Date d'expiration
    used_at = Column(DateTime, nullable=True)  # Date d'utilisation
    
    # Informations acheteur
    purchaser_firstname = Column(String, nullable=True)
    purchaser_name = Column(String, nullable=False)
    purchaser_email = Column(String, nullable=False)
    purchaser_phone = Column(String, nullable=True)
    
    # Informations bénéficiaire
    recipient_firstname = Column(String, nullable=True)
    recipient_lastname = Column(String, nullable=True)
    recipient_email = Column(String, nullable=True)
    personal_message = Column(Text, nullable=True)
    
    # Paiement
    stripe_payment_intent_id = Column(String, nullable=True)
    payment_status = Column(String, nullable=False, default="pending")  # pending, paid, failed
    
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True)
    
    # Relations
    service = relationship("Service", back_populates="gift_vouchers")
    booking = relationship("Booking", back_populates="used_gift_voucher", foreign_keys=[booking_id])

class QuestionnaireType(enum.Enum):
    PRENATAL_MASSAGE = "prenatal_massage"    # Massage prénatal
    SPA_BABY = "spa_baby"                    # Spa bébé
    WRAPPED_BATH = "wrapped_bath"            # Bain enveloppé

class QuestionnaireResponse(Base):
    __tablename__ = "questionnaire_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False)
    questionnaire_type = Column(Enum(QuestionnaireType), nullable=False)
    responses = Column(Text, nullable=False)  # JSON avec les réponses
    is_eligible = Column(Boolean, nullable=False)  # Résultat de l'évaluation
    created_at = Column(DateTime, nullable=False)
    
    # Relations
    booking = relationship("Booking", back_populates="questionnaire_response")

class Booking(Base):
    __tablename__ = "bookings"
    
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=True)  # Salle assignée
    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)
    status = Column(Enum(BookingStatus), nullable=False, default=BookingStatus.CONFIRMED)
    
    # Informations client
    customer_name = Column(String, nullable=False)
    customer_email = Column(String, nullable=False)
    customer_phone = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Paiement
    gift_voucher_id = Column(Integer, ForeignKey("gift_vouchers.id"), nullable=True)  # Bon cadeau utilisé
    stripe_payment_intent_id = Column(String, nullable=True)
    payment_status = Column(String, nullable=False, default="pending")  # pending, paid, failed
    amount_paid_cents = Column(Integer, nullable=True)  # Montant payé en centimes
    
    # Métadonnées
    created_at = Column(DateTime, nullable=False)
    hold_expires_at = Column(DateTime, nullable=True)  # Pour les holds temporaires
    
    # Relations
    service = relationship("Service", back_populates="bookings")
    room = relationship("Room", back_populates="bookings")
    practitioners = relationship("Practitioner", secondary="booking_practitioners", back_populates="bookings")
    gift_voucher = relationship("GiftVoucher", foreign_keys="[Booking.gift_voucher_id]")
    used_gift_voucher = relationship("GiftVoucher", back_populates="booking", foreign_keys="[GiftVoucher.booking_id]")
    questionnaire_response = relationship("QuestionnaireResponse", back_populates="booking", uselist=False)

    def __str__(self) -> str:
        try:
            service_name = self.service.name if getattr(self, "service", None) else "Service"
            return f"{service_name} – {self.start_datetime:%Y-%m-%d %H:%M}"
        except Exception:
            return f"Booking #{self.id}"

    def __repr__(self) -> str:
        return self.__str__()

# Table d'association pour les praticiens assignés à une réservation
from sqlalchemy import Table
booking_practitioners = Table(
    'booking_practitioners',
    Base.metadata,
    Column('booking_id', Integer, ForeignKey('bookings.id'), primary_key=True),
    Column('practitioner_id', Integer, ForeignKey('practitioners.id'), primary_key=True)
)

# Modèles d'authentification intégrés
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import hashlib

class PractitionerUser(Base):
    """Modèle pour les utilisateurs praticiens avec authentification."""
    __tablename__ = "practitioner_users"
    
    id = Column(Integer, primary_key=True, index=True)
    practitioner_id = Column(Integer, ForeignKey("practitioners.id"), nullable=False, unique=True)
    email = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    last_login = Column(DateTime, nullable=True)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relations
    practitioner = relationship("Practitioner", back_populates="user_account")
    sessions = relationship("AuthSession", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")


class AuthSession(Base):
    """Modèle pour les sessions d'authentification avec gestion des tokens."""
    __tablename__ = "auth_sessions"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("practitioner_users.id"), nullable=False)
    token_hash = Column(String, nullable=False, unique=True, index=True)
    refresh_token_hash = Column(String, nullable=True, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False)
    refresh_expires_at = Column(DateTime, nullable=True)
    is_revoked = Column(Boolean, default=False, nullable=False)
    user_agent = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relations
    user = relationship("PractitionerUser", back_populates="sessions")


class AuditLog(Base):
    """Modèle pour les logs d'audit des actions sensibles."""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("practitioner_users.id"), nullable=False)
    action = Column(String, nullable=False)  # LOGIN, LOGOUT, VIEW_BOOKINGS, etc.
    resource_type = Column(String, nullable=True)  # booking, practitioner, etc.
    resource_id = Column(Integer, nullable=True)
    details = Column(Text, nullable=True)  # JSON ou texte libre
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    success = Column(Boolean, nullable=False)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relations
    user = relationship("PractitionerUser", back_populates="audit_logs")

class Notification(Base):
    """Notifications pour le backoffice"""
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    type = Column(Enum(NotificationType), nullable=False, index=True)
    priority = Column(Enum(NotificationPriority), default=NotificationPriority.MEDIUM, nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    # Références optionnelles vers les entités concernées
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True, index=True)
    voucher_id = Column(Integer, ForeignKey("gift_vouchers.id"), nullable=True, index=True)
    
    # Métadonnées supplémentaires (JSON stringifié)
    extra_data = Column(Text, nullable=True)
    
    # État de la notification
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    read_at = Column(DateTime, nullable=True)
    
    # Relations
    booking = relationship("Booking", foreign_keys=[booking_id])
    voucher = relationship("GiftVoucher", foreign_keys=[voucher_id])
    
    def __str__(self) -> str:
        return f"Notification #{self.id}: {self.title}"
    
    def __repr__(self) -> str:
        return self.__str__()
