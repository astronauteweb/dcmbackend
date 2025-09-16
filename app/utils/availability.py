"""
Utilitaires pour la gestion des disponibilités récurrentes
"""
from datetime import datetime, date, time, timedelta
from typing import List, Optional
import json
import calendar
from app.schemas import DayOfWeek, TimeSlot


def get_weekday_number(day_of_week: DayOfWeek) -> int:
    """Convertit un jour de la semaine en numéro (0=lundi, 6=dimanche)"""
    mapping = {
        DayOfWeek.MONDAY: 0,
        DayOfWeek.TUESDAY: 1,
        DayOfWeek.WEDNESDAY: 2,
        DayOfWeek.THURSDAY: 3,
        DayOfWeek.FRIDAY: 4,
        DayOfWeek.SATURDAY: 5,
        DayOfWeek.SUNDAY: 6,
    }
    return mapping[day_of_week]


def generate_weekly_availabilities(
    practitioner_id: int,
    days_of_week: List[DayOfWeek],
    time_slots: List[TimeSlot],
    start_date: date,
    end_date: Optional[date] = None
) -> List[dict]:
    """
    Génère les créneaux de disponibilité pour une récurrence hebdomadaire
    
    Args:
        practitioner_id: ID du praticien
        days_of_week: Jours de la semaine concernés
        time_slots: Créneaux horaires
        start_date: Date de début
        end_date: Date de fin (optionnelle, par défaut 3 mois)
    
    Returns:
        Liste des disponibilités à créer
    """
    if end_date is None:
        end_date = start_date + timedelta(days=90)  # 3 mois par défaut
    
    availabilities = []
    weekday_numbers = [get_weekday_number(day) for day in days_of_week]
    
    # Pattern de récurrence pour stockage (inclut bornes de validité)
    recurrence_pattern = {
        "type": "weekly",
        "days_of_week": [day.value for day in days_of_week],
        "time_slots": [{"start": slot.start_time.isoformat(), "end": slot.end_time.isoformat()} for slot in time_slots],
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat() if end_date else None,
    }
    
    current_date = start_date
    while current_date <= end_date:
        # Vérifier si le jour actuel est dans les jours demandés
        if current_date.weekday() in weekday_numbers:
            for time_slot in time_slots:
                start_datetime = datetime.combine(current_date, time_slot.start_time)
                end_datetime = datetime.combine(current_date, time_slot.end_time)
                
                availability = {
                    "practitioner_id": practitioner_id,
                    "start_datetime": start_datetime,
                    "end_datetime": end_datetime,
                    "type": "open",
                    "is_recurring": True,
                    "recurrence_pattern": json.dumps(recurrence_pattern)
                }
                availabilities.append(availability)
        
        current_date += timedelta(days=1)
    
    return availabilities


def generate_monthly_availabilities(
    practitioner_id: int,
    days_of_month: List[int],
    time_slots: List[TimeSlot],
    start_date: date,
    end_date: Optional[date] = None
) -> List[dict]:
    """
    Génère les créneaux de disponibilité pour une récurrence mensuelle
    
    Args:
        practitioner_id: ID du praticien
        days_of_month: Jours du mois concernés (1-31)
        time_slots: Créneaux horaires
        start_date: Date de début
        end_date: Date de fin (optionnelle, par défaut 12 mois)
    
    Returns:
        Liste des disponibilités à créer
    """
    if end_date is None:
        end_date = start_date + timedelta(days=365)  # 12 mois par défaut
    
    availabilities = []
    
    # Pattern de récurrence pour stockage
    recurrence_pattern = {
        "type": "monthly",
        "days_of_month": days_of_month,
        "time_slots": [{"start": slot.start_time.isoformat(), "end": slot.end_time.isoformat()} for slot in time_slots]
    }
    
    current_date = start_date
    while current_date <= end_date:
        # Vérifier si le jour du mois actuel est dans les jours demandés
        if current_date.day in days_of_month:
            for time_slot in time_slots:
                start_datetime = datetime.combine(current_date, time_slot.start_time)
                end_datetime = datetime.combine(current_date, time_slot.end_time)
                
                availability = {
                    "practitioner_id": practitioner_id,
                    "start_datetime": start_datetime,
                    "end_datetime": end_datetime,
                    "type": "open",
                    "is_recurring": True,
                    "recurrence_pattern": json.dumps(recurrence_pattern)
                }
                availabilities.append(availability)
        
        # Passer au jour suivant
        current_date += timedelta(days=1)
        
        # Gérer les jours qui n'existent pas dans tous les mois (ex: 31)
        if current_date.day == 1:  # Nouveau mois
            # Vérifier les jours manqués du mois précédent
            prev_month = current_date - timedelta(days=1)
            last_day_of_prev_month = calendar.monthrange(prev_month.year, prev_month.month)[1]
            
            for day in days_of_month:
                if day > last_day_of_prev_month:
                    # Ce jour n'existait pas dans le mois précédent, on l'ignore
                    continue
    
    return availabilities


def validate_availability_overlap(
    practitioner_id: int,
    start_datetime: datetime,
    end_datetime: datetime,
    existing_availabilities: List[dict]
) -> bool:
    """
    Vérifie s'il y a un chevauchement avec les disponibilités existantes
    
    Args:
        practitioner_id: ID du praticien
        start_datetime: Début du nouveau créneau
        end_datetime: Fin du nouveau créneau
        existing_availabilities: Disponibilités existantes
    
    Returns:
        True s'il y a chevauchement, False sinon
    """
    for availability in existing_availabilities:
        if availability["practitioner_id"] != practitioner_id:
            continue
            
        existing_start = availability["start_datetime"]
        existing_end = availability["end_datetime"]
        
        # Vérifier le chevauchement
        if (start_datetime < existing_end and end_datetime > existing_start):
            return True
    
    return False


def merge_overlapping_slots(availabilities: List[dict]) -> List[dict]:
    """
    Fusionne les créneaux qui se chevauchent ou sont consécutifs
    
    Args:
        availabilities: Liste des disponibilités à fusionner
    
    Returns:
        Liste des disponibilités fusionnées
    """
    if not availabilities:
        return []
    
    # Trier par praticien puis par heure de début
    sorted_availabilities = sorted(
        availabilities, 
        key=lambda x: (x["practitioner_id"], x["start_datetime"])
    )
    
    merged = []
    current = sorted_availabilities[0].copy()
    
    for next_availability in sorted_availabilities[1:]:
        # Si même praticien et créneaux consécutifs/chevauchants
        if (current["practitioner_id"] == next_availability["practitioner_id"] and
            current["end_datetime"] >= next_availability["start_datetime"]):
            # Fusionner en étendant la fin si nécessaire
            current["end_datetime"] = max(current["end_datetime"], next_availability["end_datetime"])
        else:
            # Ajouter le créneau actuel et passer au suivant
            merged.append(current)
            current = next_availability.copy()
    
    # Ajouter le dernier créneau
    merged.append(current)
    
    return merged
