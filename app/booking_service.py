import logging
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models import Practitioner, Service, Availability, TimeOff, Booking, BookingStatus, AvailabilityType
from app.services.room_service import RoomService
from app.availability_service import AvailabilityService

logger = logging.getLogger(__name__)


class BookingService:
    def __init__(self, db: Session):
        self.db = db
        self.slot_interval_minutes = 15

    def get_available_slots(
        self,
        service_id: int,
        start_date: datetime,
        end_date: datetime
    ) -> List[dict]:
        service = self.db.query(Service).filter(Service.id == service_id, Service.is_active == True).first()
        if not service:
            return []

        practitioners = self.db.query(Practitioner).filter(Practitioner.is_active == True).all()
        if not practitioners:
            return []

        total_duration = service.duration_minutes + service.buffer_before_minutes + service.buffer_after_minutes

        available_slots = []
        current_time = start_date
        while current_time + timedelta(minutes=total_duration) <= end_date:
            slot_start = current_time
            slot_end = current_time + timedelta(minutes=service.duration_minutes)
            buffer_start = slot_start - timedelta(minutes=service.buffer_before_minutes)
            buffer_end = slot_end + timedelta(minutes=service.buffer_after_minutes)

            room_service = RoomService(self.db)
            if not room_service.is_room_available_for_service(service, buffer_start, buffer_end):
                current_time += timedelta(minutes=self.slot_interval_minutes)
                continue

            available_practitioner_ids = []
            for p in practitioners:
                if self._is_practitioner_available(p.id, buffer_start, buffer_end):
                    available_practitioner_ids.append(p.id)

            if len(available_practitioner_ids) >= service.requires_practitioners:
                available_slots.append({
                    "start_time": slot_start.isoformat(),
                    "end_time": slot_end.isoformat()
                })

            current_time += timedelta(minutes=self.slot_interval_minutes)

        return available_slots

    def _is_practitioner_available(
        self,
        practitioner_id: int,
        start_time: datetime,
        end_time: datetime
    ) -> bool:
        availability_service = AvailabilityService(self.db)
        effective_availabilities = availability_service.get_effective_availability_for_date(
            practitioner_id, start_time.date()
        )

        has_open_availability = False
        for avail in effective_availabilities:
            if avail.type == AvailabilityType.OPEN and (avail.start_datetime <= start_time and avail.end_datetime >= end_time):
                has_open_availability = True
                break

        if not has_open_availability:
            return False

        time_off_conflict = self.db.query(TimeOff).filter(
            TimeOff.practitioner_id == practitioner_id,
            or_(
                and_(TimeOff.start_datetime < end_time, TimeOff.end_datetime > start_time)
            )
        ).first()

        if time_off_conflict:
            return False

        booking_conflict = self.db.query(Booking).join(Booking.practitioners).filter(
            Practitioner.id == practitioner_id,
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING_HOLD]),
            or_(
                and_(Booking.start_datetime < end_time, Booking.end_datetime > start_time)
            )
        ).first()

        if booking_conflict:
            return False

        return True

    def assign_practitioners_for_booking(
        self,
        service_id: int,
        start_time: datetime,
        end_time: datetime
    ) -> Optional[List[int]]:
        service = self.db.query(Service).filter(Service.id == service_id).first()
        if not service:
            return None

        practitioners = self.db.query(Practitioner).order_by(Practitioner.id).filter(Practitioner.is_active == True).all()

        buffer_start = start_time - timedelta(minutes=service.buffer_before_minutes)
        buffer_end = end_time + timedelta(minutes=service.buffer_after_minutes)

        available_practitioners = []
        for p in practitioners:
            if self._is_practitioner_available(p.id, buffer_start, buffer_end):
                available_practitioners.append(p.id)

        if len(available_practitioners) >= service.requires_practitioners:
            assigned_ids = available_practitioners[:service.requires_practitioners]
            return assigned_ids

        return None