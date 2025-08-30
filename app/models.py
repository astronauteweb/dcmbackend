from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()

class BookingStatus(enum.Enum):
    CONFIRMED = "confirmed"
    CANCELED = "canceled"
    PENDING_HOLD = "pending_hold"

class AvailabilityType(enum.Enum):
    OPEN = "open"
    CLOSED = "closed"
    EXCEPTION = "exception"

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

class Service(Base):
    __tablename__ = "services"
    
    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("service_categories.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    duration_minutes = Column(Integer, nullable=False)
    requires_practitioners = Column(Integer, nullable=False, default=1)  # 1 ou 2
    buffer_before_minutes = Column(Integer, default=0)
    buffer_after_minutes = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    price = Column(Integer, nullable=True)  # Prix en centimes
    service_type = Column(String, nullable=True)  # individual, duo, group
    sessions_count = Column(Integer, default=1)  # Pour les packs/cycles
    
    # Relations
    category = relationship("ServiceCategory", back_populates="services")
    bookings = relationship("Booking", back_populates="service")

class Availability(Base):
    __tablename__ = "availabilities"
    
    id = Column(Integer, primary_key=True, index=True)
    practitioner_id = Column(Integer, ForeignKey("practitioners.id"), nullable=False)
    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)
    type = Column(Enum(AvailabilityType), nullable=False, default=AvailabilityType.OPEN)
    is_recurring = Column(Boolean, default=False)
    recurrence_pattern = Column(String, nullable=True)  # JSON pour pattern récurrence
    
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

class Booking(Base):
    __tablename__ = "bookings"
    
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)
    status = Column(Enum(BookingStatus), nullable=False, default=BookingStatus.CONFIRMED)
    
    # Informations client
    customer_name = Column(String, nullable=False)
    customer_email = Column(String, nullable=False)
    customer_phone = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime, nullable=False)
    hold_expires_at = Column(DateTime, nullable=True)  # Pour les holds temporaires
    
    # Relations
    service = relationship("Service", back_populates="bookings")
    practitioners = relationship("Practitioner", secondary="booking_practitioners", back_populates="bookings")

# Table d'association pour les praticiens assignés à une réservation
from sqlalchemy import Table
booking_practitioners = Table(
    'booking_practitioners',
    Base.metadata,
    Column('booking_id', Integer, ForeignKey('bookings.id'), primary_key=True),
    Column('practitioner_id', Integer, ForeignKey('practitioners.id'), primary_key=True)
)
