import logging
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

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

    def _get_least_busy_practitioners(
        self,
        available_practitioner_ids: List[int],
        num_required: int,
        booking_date: datetime
    ) -> List[int]:
        """
        From a list of available practitioners, find the ones with the fewest bookings
        in the week of the requested booking.
        """
        if not available_practitioner_ids:
            return []

        # Determine the start and end of the week for the booking_date
        start_of_week = booking_date.date() - timedelta(days=booking_date.weekday())
        end_of_week = start_of_week + timedelta(days=6)

        # Initialize workload for all available practitioners
        practitioner_workload = {p_id: 0 for p_id in available_practitioner_ids}

        # Query to get booking counts for the specified practitioners within the week
        workload_query = self.db.query(
            Practitioner.id,
            func.count(Booking.id)
        ).join(
            Booking.practitioners
        ).filter(
            Practitioner.id.in_(available_practitioner_ids),
            Booking.start_datetime >= datetime.combine(start_of_week, datetime.min.time()),
            Booking.end_datetime <= datetime.combine(end_of_week, datetime.max.time()),
            Booking.status == BookingStatus.CONFIRMED
        ).group_by(Practitioner.id).all()

        for p_id, count in workload_query:
            if p_id in practitioner_workload:
                practitioner_workload[p_id] = count

        # Sort practitioners by their workload (ascending), then by ID for deterministic tie-breaking
        sorted_practitioner_ids = sorted(practitioner_workload.keys(), key=lambda p_id: (practitioner_workload[p_id], p_id))

        return sorted_practitioner_ids[:num_required]

    def assign_practitioners_for_booking(
        self,
        service_id: int,
        start_time: datetime,
        end_time: datetime
    ) -> Optional[List[int]]:
        service = self.db.query(Service).filter(Service.id == service_id).first()
        if not service:
            return None

        practitioners = self.db.query(Practitioner).filter(Practitioner.is_active == True).all()

        buffer_start = start_time - timedelta(minutes=service.buffer_before_minutes)
        buffer_end = end_time + timedelta(minutes=service.buffer_after_minutes)

        available_practitioner_ids = []
        for p in practitioners:
            if self._is_practitioner_available(p.id, buffer_start, buffer_end):
                available_practitioner_ids.append(p.id)

        if len(available_practitioner_ids) >= service.requires_practitioners:
            # New logic: get the least busy practitioners instead of the first available
            assigned_ids = self._get_least_busy_practitioners(
                available_practitioner_ids=available_practitioner_ids,
                num_required=service.requires_practitioners,
                booking_date=start_time
            )
            return assigned_ids

        return None