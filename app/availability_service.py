import json
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models import Practitioner, Availability, AvailabilityType

class AvailabilityService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_weekly_availability(
        self,
        practitioner_id: int,
        day_of_week: int,  # 0=Lundi, 6=Dimanche
        start_time: str,   # Format "HH:MM"
        end_time: str,     # Format "HH:MM"
        effective_from: date
    ) -> Availability:
        """
        Crée une disponibilité récurrente hebdomadaire.
        """
        # Vérifier les conflits avant création
        if self._has_weekly_conflict(practitioner_id, day_of_week, start_time, end_time, effective_from):
            raise ValueError("Conflit de disponibilité détecté")
        
        # Créer le pattern de récurrence JSON
        recurrence_pattern = {
            "day_of_week": day_of_week,
            "start_time": start_time,
            "end_time": end_time,
            "effective_from": effective_from.isoformat()
        }
        
        # Calculer les dates de début et fin pour la première occurrence
        # Trouver le prochain jour correspondant au day_of_week
        days_ahead = day_of_week - effective_from.weekday()
        if days_ahead < 0:  # Le jour est déjà passé cette semaine
            days_ahead += 7
        
        first_occurrence = effective_from + timedelta(days=days_ahead)
        start_datetime = datetime.combine(first_occurrence, datetime.strptime(start_time, "%H:%M").time())
        end_datetime = datetime.combine(first_occurrence, datetime.strptime(end_time, "%H:%M").time())
        
        availability = Availability(
            practitioner_id=practitioner_id,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            type=AvailabilityType.OPEN,
            is_recurring=True,
            recurrence_pattern=json.dumps(recurrence_pattern)
        )
        
        self.db.add(availability)
        self.db.commit()
        self.db.refresh(availability)
        
        return availability
    
    def create_exception_availability(
        self,
        practitioner_id: int,
        start_datetime: datetime,
        end_datetime: datetime,
        availability_type: AvailabilityType,
        reason: str = None
    ) -> Availability:
        """
        Crée une exception ponctuelle (fermeture ou ouverture exceptionnelle).
        """
        # Créer le pattern pour l'exception
        exception_pattern = {
            "type": "exception",
            "reason": reason,
            "original_type": availability_type.value
        }
        
        availability = Availability(
            practitioner_id=practitioner_id,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            type=availability_type,
            is_recurring=False,
            recurrence_pattern=json.dumps(exception_pattern)
        )
        
        self.db.add(availability)
        self.db.commit()
        self.db.refresh(availability)
        
        return availability
    
    def get_effective_availability_for_date(
        self,
        practitioner_id: int,
        target_date: date
    ) -> List[Availability]:
        """
        Calcule la disponibilité effective pour une date donnée.
        Prend en compte les récurrences et les exceptions.
        """
        effective_availabilities = []
        
        # 1. Récupérer les exceptions pour cette date
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())
        
        exceptions = self.db.query(Availability).filter(
            Availability.practitioner_id == practitioner_id,
            Availability.is_recurring == False,
            Availability.start_datetime >= start_of_day,
            Availability.start_datetime <= end_of_day
        ).all()
        
        # Si il y a des exceptions, elles prennent priorité
        if exceptions:
            return exceptions
        
        # 2. Récupérer les disponibilités récurrentes UNIQUES par pattern
        recurring_availabilities = self.db.query(Availability).filter(
            Availability.practitioner_id == practitioner_id,
            Availability.is_recurring == True,
            Availability.type == AvailabilityType.OPEN
        ).all()
        
        # 3. Déduplication des patterns pour éviter les répétitions
        seen_patterns = set()
        unique_recurring = []
        for avail in recurring_availabilities:
            if avail.recurrence_pattern and avail.recurrence_pattern not in seen_patterns:
                seen_patterns.add(avail.recurrence_pattern)
                unique_recurring.append(avail)
        
        # 4. Vérifier si une récurrence s'applique à cette date
        target_weekday = target_date.weekday()
        
        print(f"DEBUG: Date cible {target_date}, jour semaine {target_weekday}")
        print(f"DEBUG: {len(unique_recurring)} patterns récurrents à vérifier")
        
        for recurring in unique_recurring:
            if recurring.recurrence_pattern:
                pattern = json.loads(recurring.recurrence_pattern)
                print(f"DEBUG: Pattern pour praticien {practitioner_id}: {pattern}")
                
                # Support ancien format (single day_of_week)
                if pattern.get("day_of_week") == target_weekday:
                    # Vérifier si la date est après effective_from
                    effective_from = datetime.fromisoformat(pattern["effective_from"]).date()
                    if target_date >= effective_from:
                        print(f"DEBUG: Ancien format appliqué pour {target_date}")
                        # Créer une availability virtuelle pour cette date
                        virtual_availability = Availability(
                            practitioner_id=practitioner_id,
                            start_datetime=datetime.combine(
                                target_date, 
                                datetime.strptime(pattern["start_time"], "%H:%M").time()
                            ),
                            end_datetime=datetime.combine(
                                target_date,
                                datetime.strptime(pattern["end_time"], "%H:%M").time()
                            ),
                            type=AvailabilityType.OPEN,
                            is_recurring=True,
                            recurrence_pattern=recurring.recurrence_pattern
                        )
                        effective_availabilities.append(virtual_availability)
                
                # Support nouveau format (bulk creation avec days_of_week array)
                elif pattern.get("type") == "weekly" and "days_of_week" in pattern:
                    days_of_week_names = pattern.get("days_of_week", [])
                    time_slots = pattern.get("time_slots", [])
                    
                    # Convertir les noms de jours en numéros (monday=0, tuesday=1, etc.)
                    day_name_to_number = {
                        "monday": 0, "tuesday": 1, "wednesday": 2, 
                        "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6
                    }
                    days_of_week_numbers = [day_name_to_number.get(day.lower()) for day in days_of_week_names if day.lower() in day_name_to_number]
                    
                    print(f"DEBUG: Pattern weekly - jours {days_of_week_names} -> {days_of_week_numbers}")
                    print(f"DEBUG: Target weekday {target_weekday} in {days_of_week_numbers}? {target_weekday in days_of_week_numbers}")
                    
                    # Vérifier si la date cible correspond à un jour de la semaine
                    if target_weekday in days_of_week_numbers:
                        print(f"DEBUG: Nouveau format appliqué pour {target_date}")
                        # Créer des availabilities virtuelles pour chaque time_slot
                        for time_slot in time_slots:
                            # Support des deux formats de clés
                            start_time_str = time_slot.get("start_time") or time_slot.get("start", "09:00")
                            end_time_str = time_slot.get("end_time") or time_slot.get("end", "17:00")
                            
                            # Gérer le format HH:MM:SS en enlevant les secondes si présentes
                            if start_time_str.count(':') == 2:
                                start_time_str = ':'.join(start_time_str.split(':')[:2])
                            if end_time_str.count(':') == 2:
                                end_time_str = ':'.join(end_time_str.split(':')[:2])
                            
                            start_time = datetime.strptime(start_time_str, "%H:%M").time()
                            end_time = datetime.strptime(end_time_str, "%H:%M").time()
                            
                            print(f"DEBUG: Créneau virtuel créé {start_time}-{end_time}")
                            
                            virtual_availability = Availability(
                                practitioner_id=practitioner_id,
                                start_datetime=datetime.combine(target_date, start_time),
                                end_datetime=datetime.combine(target_date, end_time),
                                type=AvailabilityType.OPEN,
                                is_recurring=True,
                                recurrence_pattern=recurring.recurrence_pattern
                            )
                            effective_availabilities.append(virtual_availability)
                
                # Support format mensuel
                elif pattern.get("type") == "monthly" and "days_of_month" in pattern:
                    days_of_month = pattern.get("days_of_month", [])
                    time_slots = pattern.get("time_slots", [])
                    start_date = datetime.fromisoformat(pattern["start_date"]).date()
                    end_date_str = pattern.get("end_date")
                    end_date = datetime.fromisoformat(end_date_str).date() if end_date_str else None
                    
                    # Vérifier si la date cible est dans la plage et correspond à un jour du mois
                    if (target_date >= start_date and 
                        (end_date is None or target_date <= end_date) and
                        target_date.day in days_of_month):
                        
                        # Créer des availabilities virtuelles pour chaque time_slot
                        for time_slot in time_slots:
                            virtual_availability = Availability(
                                practitioner_id=practitioner_id,
                                start_datetime=datetime.combine(
                                    target_date, 
                                    datetime.strptime(time_slot["start_time"], "%H:%M").time()
                                ),
                                end_datetime=datetime.combine(
                                    target_date,
                                    datetime.strptime(time_slot["end_time"], "%H:%M").time()
                                ),
                                type=AvailabilityType.OPEN,
                                is_recurring=True,
                                recurrence_pattern=recurring.recurrence_pattern
                            )
                            effective_availabilities.append(virtual_availability)
        
        return effective_availabilities
    
    def update_weekly_availability(
        self,
        availability_id: int,
        start_time: str = None,
        end_time: str = None
    ) -> Optional[Availability]:
        """
        Met à jour une disponibilité récurrente.
        """
        availability = self.db.query(Availability).filter(
            Availability.id == availability_id,
            Availability.is_recurring == True
        ).first()
        
        if not availability:
            return None
        
        # Récupérer le pattern actuel
        pattern = json.loads(availability.recurrence_pattern)
        
        # Mettre à jour les heures si fournies
        if start_time:
            pattern["start_time"] = start_time
        if end_time:
            pattern["end_time"] = end_time
        
        # Sauvegarder le nouveau pattern
        availability.recurrence_pattern = json.dumps(pattern)
        
        # Mettre à jour aussi les datetime de l'occurrence de référence
        if start_time:
            availability.start_datetime = availability.start_datetime.replace(
                hour=datetime.strptime(start_time, "%H:%M").hour,
                minute=datetime.strptime(start_time, "%H:%M").minute
            )
        if end_time:
            availability.end_datetime = availability.end_datetime.replace(
                hour=datetime.strptime(end_time, "%H:%M").hour,
                minute=datetime.strptime(end_time, "%H:%M").minute
            )
        
        self.db.commit()
        self.db.refresh(availability)
        
        return availability
    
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
    
    def _has_weekly_conflict(
        self,
        practitioner_id: int,
        day_of_week: int,
        start_time: str,
        end_time: str,
        effective_from: date
    ) -> bool:
        """
        Vérifie s'il y a un conflit avec une disponibilité récurrente existante.
        """
        existing_availabilities = self.db.query(Availability).filter(
            Availability.practitioner_id == practitioner_id,
            Availability.is_recurring == True,
            Availability.type == AvailabilityType.OPEN
        ).all()
        
        for existing in existing_availabilities:
            if existing.recurrence_pattern:
                pattern = json.loads(existing.recurrence_pattern)
                
                # Même jour de la semaine
                if pattern.get("day_of_week") == day_of_week:
                    existing_start = pattern.get("start_time")
                    existing_end = pattern.get("end_time")
                    existing_from = datetime.fromisoformat(pattern["effective_from"]).date()
                    
                    # Vérifier si les périodes se chevauchent
                    if effective_from >= existing_from:
                        # Convertir en minutes pour comparaison
                        new_start_min = self._time_to_minutes(start_time)
                        new_end_min = self._time_to_minutes(end_time)
                        existing_start_min = self._time_to_minutes(existing_start)
                        existing_end_min = self._time_to_minutes(existing_end)
                        
                        # Vérifier le chevauchement
                        if not (new_end_min <= existing_start_min or new_start_min >= existing_end_min):
                            return True
        
        return False
    
    def _time_to_minutes(self, time_str: str) -> int:
        """Convertit une heure HH:MM en minutes depuis minuit."""
        hours, minutes = map(int, time_str.split(':'))
        return hours * 60 + minutes
