from pydantic import BaseModel, EmailStr, validator
from datetime import datetime, date, time
from typing import Optional, List, Union
from enum import Enum

# Service Category Schemas
class ServiceCategoryBase(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    is_active: bool = True
    display_order: int = 0

class ServiceCategoryCreate(ServiceCategoryBase):
    pass

class ServiceCategoryOut(ServiceCategoryBase):
    id: int
    
    class Config:
        from_attributes = True

# Service Schemas
class ServiceBase(BaseModel):
    category_id: int
    name: str
    description: Optional[str] = None
    detailed_description: Optional[str] = None
    benefits: Optional[str] = None
    target_audience: Optional[str] = None
    duration_minutes: int
    requires_practitioners: int = 1
    buffer_before_minutes: int = 0
    buffer_after_minutes: int = 0
    is_active: bool = True
    price: Optional[int] = None
    service_type: Optional[str] = None
    sessions_count: int = 1
    room_type_required: Optional[str] = None

class ServiceCreate(ServiceBase):
    pass

class ServiceOut(ServiceBase):
    id: int
    category: ServiceCategoryOut
    
    @validator('room_type_required', pre=True, always=True)
    def serialize_room_type(cls, v):
        if v is None:
            return None
        # Si c'est un enum, retourner sa valeur string
        if hasattr(v, 'value'):
            return v.value
        return v
    
    class Config:
        from_attributes = True

# Booking Schemas
class CreateBookingRequest(BaseModel):
    service_id: int
    start_time: str  # ISO format
    customer_name: str
    customer_email: str
    customer_phone: Optional[str] = None
    notes: Optional[str] = None
    voucher_number: Optional[str] = None

class CreateAdminBookingRequest(BaseModel):
    """Schema pour créer une réservation depuis le back-office (bypass paiement)."""
    service_id: int
    start_time: str  # ISO format
    customer_name: str
    customer_email: str
    customer_phone: Optional[str] = None
    notes: Optional[str] = None
    admin_notes: Optional[str] = None  # Notes administratives internes

class PractitionerInfo(BaseModel):
    id: int
    name: str

class ServiceInfo(BaseModel):
    id: int
    name: str
    duration_minutes: int
    buffer_before_minutes: int = 0
    buffer_after_minutes: int = 0
    room_type_required: Optional[str] = None

class BookingResponse(BaseModel):
    id: int
    service_id: int
    start_time: str
    end_time: str
    status: str
    customer_name: str
    customer_email: str
    customer_phone: Optional[str] = None
    notes: Optional[str] = None
    created_at: str
    practitioners: List[PractitionerInfo] = []
    room: Optional[dict] = None
    service: Optional[ServiceInfo] = None

class SlotResponse(BaseModel):
    start_time: str
    end_time: str

# Legacy booking schemas for compatibility
class BookingRequest(BaseModel):
    service_id: int
    start_datetime: datetime
    customer_name: str
    customer_email: EmailStr
    customer_phone: Optional[str] = None
    notes: Optional[str] = None

class BookingOut(BaseModel):
    id: int
    service_id: int
    start_datetime: datetime
    end_datetime: datetime
    status: str
    customer_name: str
    customer_email: str
    customer_phone: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

# Legacy schemas for compatibility
class ReservationBase(BaseModel):
    name: str
    email: EmailStr
    service: str
    date: datetime
    notes: Optional[str] = None

class ReservationCreate(ReservationBase):
    pass

class ReservationUpdate(ReservationBase):
    pass

class ReservationOut(ReservationBase):
    id: int
    class Config:
        from_attributes = True

# Availability Schemas
class DayOfWeek(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"

class TimeSlot(BaseModel):
    start_time: time
    end_time: time

class WeeklyAvailabilityCreate(BaseModel):
    practitioner_id: int
    days_of_week: List[DayOfWeek]
    time_slots: List[TimeSlot]
    start_date: date
    end_date: Optional[date] = None  # Si None, récurrence infinie
    
    @validator('time_slots')
    def validate_time_slots(cls, v):
        for slot in v:
            if slot.start_time >= slot.end_time:
                raise ValueError('start_time must be before end_time')
        return v

class MonthlyAvailabilityCreate(BaseModel):
    practitioner_id: int
    days_of_month: List[int]  # 1-31
    time_slots: List[TimeSlot]
    start_date: date
    end_date: Optional[date] = None
    
    @validator('days_of_month')
    def validate_days_of_month(cls, v):
        for day in v:
            if day < 1 or day > 31:
                raise ValueError('days_of_month must be between 1 and 31')
        return v
    
    @validator('time_slots')
    def validate_time_slots(cls, v):
        for slot in v:
            if slot.start_time >= slot.end_time:
                raise ValueError('start_time must be before end_time')
        return v

class AvailabilityOut(BaseModel):
    id: int
    practitioner_id: int
    start_datetime: datetime
    end_datetime: datetime
    type: str
    
    class Config:
        from_attributes = True

class AvailabilityBulkResponse(BaseModel):
    created_count: int
    availabilities: List[AvailabilityOut]
    message: str


# Authentication Schemas
class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class TokenVerificationResponse(BaseModel):
    valid: bool
    user_id: Optional[int] = None
    expires_at: Optional[datetime] = None

class PractitionerUserResponse(BaseModel):
    id: int
    email: str
    practitioner: dict
    last_login: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class CreatePractitionerUserRequest(BaseModel):
    practitioner_id: int
    email: str
    password: str

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

class GiftVoucherBase(BaseModel):
    amount_cents: int
    service_id: Optional[int] = None
    purchaser_firstname: str
    purchaser_name: str
    purchaser_email: EmailStr
    purchaser_phone: Optional[str] = None
    recipient_firstname: Optional[str] = None
    recipient_lastname: Optional[str] = None
    recipient_email: Optional[EmailStr] = None
    personal_message: Optional[str] = None

class GiftVoucherCreate(GiftVoucherBase):
    validity_months: int = 9

class GiftVoucherOut(GiftVoucherBase):
    id: int
    voucher_number: str
    status: str
    created_at: datetime
    expires_at: date
    used_at: Optional[datetime] = None
    service: Optional[ServiceOut] = None

    class Config:
        from_attributes = True

class AuditLogResponse(BaseModel):
    id: int
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[int] = None
    details: Optional[str] = None
    success: bool
    error_message: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True
