import json
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models import Practitioner, Availability, AvailabilityType

class AvailabilityService:
    def __init__(self, db: Session):
        self.db = db
    
    
    def get_effective_availability_for_date(
        self,
        practitioner_id: int,
        target_date: date
    ) -> List[Availability]:
        """
        Récupère les disponibilités ponctuelles pour une date donnée.
        Système simplifié : plus de récurrences ni d'exceptions.
        """
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())
        
        # Récupérer directement les disponibilités pour cette date
        availabilities = self.db.query(Availability).filter(
            Availability.practitioner_id == practitioner_id,
            Availability.type == AvailabilityType.OPEN,
            Availability.start_datetime >= start_of_day,
            Availability.start_datetime < end_of_day
        ).all()
        
        return availabilities
    
    def create_daily_availability(
        self,
        practitioner_id: int,
        target_date: date,
        time_slots: List[dict]
    ) -> List[Availability]:
        """
        Crée des disponibilités ponctuelles pour une journée.
        time_slots: [{"start": "11:00", "end": "13:00"}, {"start": "15:00", "end": "18:00"}]
        """
        created_availabilities = []
        
        for slot in time_slots:
            start_time = datetime.strptime(slot["start"], "%H:%M").time()
            end_time = datetime.strptime(slot["end"], "%H:%M").time()
            
            availability = Availability(
                practitioner_id=practitioner_id,
                start_datetime=datetime.combine(target_date, start_time),
                end_datetime=datetime.combine(target_date, end_time),
                type=AvailabilityType.OPEN
            )
            
            self.db.add(availability)
            created_availabilities.append(availability)
        
        self.db.commit()
        
        for avail in created_availabilities:
            self.db.refresh(avail)
        
        return created_availabilities
    
    def delete_availability(self, availability_id: int) -> bool:
        """
        Supprime une disponibilité.
        """
        availability = self.db.query(Availability).filter(
            Availability.id == availability_id
        ).first()
        
        if not availability:
            return False
        
        self.db.delete(availability)
        self.db.commit()
        
        return True
    
