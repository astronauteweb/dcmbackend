from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models import Practitioner, Service, Availability, TimeOff, Booking, BookingStatus, AvailabilityType, Room, RoomType
from app.services.room_service import RoomService

class BookingService:
    def __init__(self, db: Session):
        self.db = db
        self.slot_interval_minutes = 60  # Créneaux d'1 heure
    
    def get_available_slots(
        self, 
        service_id: int, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[dict]:
        """
        Calcule les créneaux disponibles pour un service donné sur une période.
        Retourne une liste de créneaux avec start_time et end_time.
        """
        # Récupérer le service
        service = self.db.query(Service).filter(
            Service.id == service_id,
            Service.is_active == True
        ).first()
        
        if not service:
            return []
        
        # Récupérer tous les praticiens actifs
        practitioners = self.db.query(Practitioner).filter(
            Practitioner.is_active == True
        ).all()
        
        if not practitioners:
            return []
        
        # Calculer la durée totale avec buffers
        total_duration = (
            service.duration_minutes + 
            service.buffer_before_minutes + 
            service.buffer_after_minutes
        )
        
        available_slots = []
        
        # Générer les slots par intervalle de 15 minutes
        current_time = start_date
        while current_time + timedelta(minutes=total_duration) <= end_date:
            slot_start = current_time
            slot_end = current_time + timedelta(minutes=service.duration_minutes)
            buffer_start = slot_start - timedelta(minutes=service.buffer_before_minutes)
            buffer_end = slot_end + timedelta(minutes=service.buffer_after_minutes)
            
            # Vérifier d'abord la disponibilité des salles AVEC BUFFERS
            room_service = RoomService(self.db)
            if not room_service.is_room_available_for_service(service, buffer_start, buffer_end):
                current_time += timedelta(minutes=self.slot_interval_minutes)
                continue
            
            if service.requires_practitioners == 1:
                # Service solo - vérifier disponibilité du créneau principal + buffers
                if self._is_slot_available_for_solo_with_buffers(slot_start, slot_end, buffer_start, buffer_end, practitioners):
                    available_slots.append({
                        "start_time": slot_start.isoformat(),
                        "end_time": buffer_end.isoformat()
                    })
            else:
                # Service joint - vérifier disponibilité du créneau principal + buffers
                if self._is_slot_available_for_joint_with_buffers(slot_start, slot_end, buffer_start, buffer_end, practitioners):
                    available_slots.append({
                        "start_time": slot_start.isoformat(),
                        "end_time": buffer_end.isoformat()
                    })
            
            current_time += timedelta(minutes=self.slot_interval_minutes)
        
        return available_slots
    
    def _is_slot_available_for_solo_with_buffers(
        self,
        slot_start: datetime,
        slot_end: datetime,
        buffer_start: datetime,
        buffer_end: datetime,
        practitioners: List[Practitioner]
    ) -> bool:
        """Vérifie si au moins un praticien est disponible pour un service solo avec buffers."""
        for practitioner in practitioners:
            # Vérifier que le créneau PRINCIPAL est dans les disponibilités
            if self._is_practitioner_available_for_main_slot(practitioner.id, slot_start, slot_end):
                # Vérifier que les BUFFERS n'ont pas de conflits avec d'autres réservations
                if self._has_no_booking_conflicts(practitioner.id, buffer_start, buffer_end):
                    return True
        return False
    
    def _is_slot_available_for_solo(
        self, 
        start_time: datetime, 
        end_time: datetime, 
        practitioners: List[Practitioner]
    ) -> bool:
        """Vérifie si au moins un praticien est disponible pour un service solo."""
        for practitioner in practitioners:
            if self._is_practitioner_available(practitioner.id, start_time, end_time):
                return True
        return False
    
    def _is_slot_available_for_joint(
        self, 
        buffer_start: datetime, 
        buffer_end: datetime, 
        practitioners: List[Practitioner]
    ) -> bool:
        """Vérifie si tous les praticiens sont disponibles pour le créneau."""
        if len(practitioners) < 2:
            return False
        
        for practitioner in practitioners:
            if not self._is_practitioner_available(practitioner.id, buffer_start, buffer_end):
                return False
        return True
    
    def _is_practitioner_available(
        self, 
        practitioner_id: int, 
        start_time: datetime, 
        end_time: datetime
    ) -> bool:
        """Vérifie si un praticien est disponible sur un créneau donné."""
        
        # 1. Vérifier les disponibilités effectives (récurrentes + exceptions)
        from app.availability_service import AvailabilityService
        availability_service = AvailabilityService(self.db)
        
        effective_availabilities = availability_service.get_effective_availability_for_date(
            practitioner_id, start_time.date()
        )
        
        
        # Vérifier qu'il y a au moins une disponibilité OPEN qui couvre le créneau PRINCIPAL (sans buffers)
        has_open_availability = False
        for avail in effective_availabilities:
            if avail.type == AvailabilityType.OPEN:
                # Vérification de couverture : le créneau PRINCIPAL doit être entièrement dans la disponibilité
                # On ne vérifie PAS les buffers ici - ils servent juste à éviter les chevauchements
                covers_start = avail.start_datetime <= start_time
                covers_end = avail.end_datetime >= end_time
                
                if covers_start and covers_end:
                    has_open_availability = True
                    break
        
        if not has_open_availability:
            return False
        
        # 2. Vérifier les congés/absences
        time_off_conflict = self.db.query(TimeOff).filter(
            TimeOff.practitioner_id == practitioner_id,
            or_(
                and_(TimeOff.start_datetime <= start_time, TimeOff.end_datetime > start_time),
                and_(TimeOff.start_datetime < end_time, TimeOff.end_datetime >= end_time),
                and_(TimeOff.start_datetime >= start_time, TimeOff.end_datetime <= end_time)
            )
        ).first()
        
        if time_off_conflict:
            return False
        
        # 3. Vérifier les réservations existantes - LOGIQUE CORRIGÉE
        booking_conflict = self.db.query(Booking).join(
            Booking.practitioners
        ).filter(
            Practitioner.id == practitioner_id,
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING_HOLD]),
            # Chevauchement: (start_time < booking_end) AND (end_time > booking_start)
            and_(
                start_time < Booking.end_datetime,
                end_time > Booking.start_datetime
            )
        ).first()
        
        if booking_conflict:
            return False
        
        return True
    
    def _is_practitioner_available_for_main_slot(
        self, 
        practitioner_id: int, 
        slot_start: datetime, 
        slot_end: datetime
    ) -> bool:
        """Vérifie si un praticien est disponible pour le créneau principal (sans buffers)."""
        
        # 1. Vérifier les disponibilités effectives
        from app.availability_service import AvailabilityService
        availability_service = AvailabilityService(self.db)
        
        effective_availabilities = availability_service.get_effective_availability_for_date(
            practitioner_id, slot_start.date()
        )
        
        # Vérifier qu'il y a au moins une disponibilité OPEN qui couvre le créneau PRINCIPAL
        has_open_availability = False
        for avail in effective_availabilities:
            if avail.type == AvailabilityType.OPEN:
                covers_start = avail.start_datetime <= slot_start
                covers_end = avail.end_datetime >= slot_end
                
                if covers_start and covers_end:
                    has_open_availability = True
                    break
        
        if not has_open_availability:
            return False
        
        # 2. Vérifier les congés/absences sur le créneau principal
        time_off_conflict = self.db.query(TimeOff).filter(
            TimeOff.practitioner_id == practitioner_id,
            or_(
                and_(TimeOff.start_datetime <= slot_start, TimeOff.end_datetime > slot_start),
                and_(TimeOff.start_datetime < slot_end, TimeOff.end_datetime >= slot_end),
                and_(TimeOff.start_datetime >= slot_start, TimeOff.end_datetime <= slot_end)
            )
        ).first()
        
        return time_off_conflict is None
    
    def _has_no_booking_conflicts(
        self, 
        practitioner_id: int, 
        buffer_start: datetime, 
        buffer_end: datetime
    ) -> bool:
        """Vérifie qu'il n'y a pas de conflits de réservation sur la période avec buffers."""
        
        # 1. Vérifier les conflits de réservation AVEC BUFFERS
        # Pour chaque réservation existante, calculer sa période totale (service + buffer_after)
        existing_bookings = self.db.query(Booking).join(
            Booking.practitioners
        ).filter(
            Practitioner.id == practitioner_id,
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING_HOLD])
        ).all()
        
        for existing_booking in existing_bookings:
            # Calculer la fin réelle de la réservation existante (avec son buffer)
            existing_service_end = existing_booking.start_datetime + timedelta(minutes=existing_booking.service.duration_minutes)
            existing_buffer_end = existing_service_end + timedelta(minutes=existing_booking.service.buffer_after_minutes)
            
            # Vérifier le chevauchement entre la nouvelle période et la période existante (avec buffers)
            if (buffer_start < existing_buffer_end and buffer_end > existing_booking.start_datetime):
                return False
        
        
        # 2. Vérifier que le praticien est disponible pendant TOUTE la période buffer
        from app.availability_service import AvailabilityService
        availability_service = AvailabilityService(self.db)
        
        effective_availabilities = availability_service.get_effective_availability_for_date(
            practitioner_id, buffer_start.date()
        )
        
        # Vérifier qu'il y a une disponibilité OPEN qui couvre TOUTE la période buffer
        for avail in effective_availabilities:
            if avail.type == AvailabilityType.OPEN:
                covers_start = avail.start_datetime <= buffer_start
                covers_end = avail.end_datetime >= buffer_end
                
                if covers_start and covers_end:
                    return True
        
        return False
    
    def _is_slot_available_for_joint_with_buffers(
        self,
        slot_start: datetime,
        slot_end: datetime,
        buffer_start: datetime,
        buffer_end: datetime,
        practitioners: List[Practitioner]
    ) -> bool:
        """Vérifie si TOUS les praticiens requis sont disponibles simultanément pour un service joint avec buffers."""
        # Pour un service joint (ex: Massage prénatal duo), on doit avoir au moins 2 praticiens
        if len(practitioners) < 2:
            return False
        
        # Compter les praticiens réellement disponibles
        available_count = 0
        for practitioner in practitioners:
            # Vérifier que le créneau PRINCIPAL est dans les disponibilités
            if self._is_practitioner_available_for_main_slot(practitioner.id, slot_start, slot_end):
                # Vérifier que les BUFFERS n'ont pas de conflits
                if self._has_no_booking_conflicts(practitioner.id, buffer_start, buffer_end):
                    available_count += 1
        
        # Pour un service joint, on doit avoir au moins 2 praticiens disponibles simultanément
        return available_count >= 2
    
    def assign_practitioners_for_booking(
        self, 
        service_id: int, 
        start_time: datetime, 
        end_time: datetime
    ) -> Optional[List[int]]:
        """
        Assigne automatiquement les praticiens pour une réservation.
        Retourne la liste des IDs des praticiens assignés ou None si impossible.
        """
        service = self.db.query(Service).filter(Service.id == service_id).first()
        if not service:
            return None
        
        practitioners = self.db.query(Practitioner).filter(
            Practitioner.is_active == True
        ).all()
        
        # Calculer les temps avec buffers
        buffer_start = start_time - timedelta(minutes=service.buffer_before_minutes)
        buffer_end = end_time + timedelta(minutes=service.buffer_after_minutes)
        
        if service.requires_practitioners == 1:
            # Service solo - utiliser la même logique que pour l'affichage des slots
            for practitioner in practitioners:
                # Vérifier que le créneau PRINCIPAL est dans les disponibilités
                if self._is_practitioner_available_for_main_slot(practitioner.id, start_time, end_time):
                    # Vérifier que les BUFFERS n'ont pas de conflits
                    if self._has_no_booking_conflicts(practitioner.id, buffer_start, buffer_end):
                        return [practitioner.id]
            return None
        else:
            # Service joint (ex: Massage prénatal duo) - TOUS les praticiens requis doivent être disponibles simultanément
            available_practitioners = []
            for practitioner in practitioners:
                # Vérifier que le créneau PRINCIPAL est dans les disponibilités
                if self._is_practitioner_available_for_main_slot(practitioner.id, start_time, end_time):
                    # Vérifier que les BUFFERS n'ont pas de conflits
                    if self._has_no_booking_conflicts(practitioner.id, buffer_start, buffer_end):
                        available_practitioners.append(practitioner.id)
            
            # Pour un service joint, on doit avoir EXACTEMENT le nombre de praticiens requis disponibles
            if len(available_practitioners) >= service.requires_practitioners:
                return available_practitioners[:service.requires_practitioners]
            return None
