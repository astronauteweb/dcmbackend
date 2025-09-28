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
        # Créneaux horaires fixes adaptés aux prestations longues (jusqu'à 2h)
        # 12h supprimé : pas le temps pour 2h avant pause déjeuner
        # 17h supprimé : prestation de 2h finirait après fermeture (18h)
        self.hourly_slots = ['09:00', '10:00', '11:00', '14:00', '15:00', '16:00']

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
        target_date = start_date.date()

        available_slots = []
        
        # Itérer sur les créneaux horaires fixes
        for hour_slot in self.hourly_slots:
            hour, minute = map(int, hour_slot.split(':'))
            slot_start = datetime.combine(target_date, datetime.min.time().replace(hour=hour, minute=minute))
            
            # Calculer la fin avec buffers (durée totale réservée)
            buffer_start = slot_start
            buffer_end = slot_start + timedelta(minutes=total_duration)

            # Vérifier disponibilité des salles
            room_service = RoomService(self.db)
            if not room_service.is_room_available_for_service(service, buffer_start, buffer_end):
                continue

            # Vérifier disponibilité des praticiens
            available_practitioner_ids = []
            for p in practitioners:
                if self._is_practitioner_available(p.id, buffer_start, buffer_end):
                    available_practitioner_ids.append(p.id)

            # Si assez de praticiens disponibles, ajouter le créneau
            if len(available_practitioner_ids) >= service.requires_practitioners:
                available_slots.append({
                    "start_time": slot_start.isoformat(),
                    "end_time": buffer_end.isoformat()  # Retourner la fin avec buffers
                })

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

        # Vérifier les conflits avec les réservations existantes
        # IMPORTANT: Prendre en compte les buffers après chaque réservation
        existing_bookings = self.db.query(Booking).join(Booking.practitioners).filter(
            Practitioner.id == practitioner_id,
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING_HOLD])
        ).all()

        for booking in existing_bookings:
            # Récupérer le service pour connaître les buffers
            booking_service = self.db.query(Service).filter(Service.id == booking.service_id).first()
            if booking_service:
                # Calculer la fin réelle avec buffers
                booking_end_with_buffer = booking.end_datetime + timedelta(minutes=booking_service.buffer_after_minutes)
                
                # Vérifier le conflit avec la fin incluant les buffers
                if booking.start_datetime < end_time and booking_end_with_buffer > start_time:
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