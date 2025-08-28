from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional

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
        orm_mode = True
