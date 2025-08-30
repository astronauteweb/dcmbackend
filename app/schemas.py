from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List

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
    duration_minutes: int
    requires_practitioners: int = 1
    buffer_before_minutes: int = 0
    buffer_after_minutes: int = 0
    is_active: bool = True
    price: Optional[int] = None
    service_type: Optional[str] = None
    sessions_count: int = 1

class ServiceCreate(ServiceBase):
    pass

class ServiceOut(ServiceBase):
    id: int
    category: ServiceCategoryOut
    
    class Config:
        from_attributes = True

# Booking Schemas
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
