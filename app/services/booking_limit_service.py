"""
Service pour la gestion des limites de réservation
"""

from typing import Optional
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session

from app.models import Booking


class BookingLimitService:
    """Service pour gérer les limites de réservation"""
    
    # Configuration des limites
    MAX_BOOKING_ADVANCE_MONTHS = 1.5  # 1.5 mois maximum à l'avance
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_max_booking_date(self, from_date: Optional[date] = None) -> date:
        """
        Calcule la date maximum de réservation autorisée
        
        Args:
            from_date: Date de référence (aujourd'hui par défaut)
            
        Returns:
            Date maximum de réservation
        """
        if from_date is None:
            from_date = date.today()
        
        # Calculer 1.5 mois = 45 jours
        days_advance = int(self.MAX_BOOKING_ADVANCE_MONTHS * 30)
        max_date = from_date + timedelta(days=days_advance)
        
        return max_date
    
    def is_booking_date_allowed(self, booking_date: date, from_date: Optional[date] = None) -> bool:
        """
        Vérifie si une date de réservation est autorisée
        
        Args:
            booking_date: Date de la réservation souhaitée
            from_date: Date de référence (aujourd'hui par défaut)
            
        Returns:
            True si la date est autorisée
        """
        if from_date is None:
            from_date = date.today()
        
        # Vérifier que la date n'est pas dans le passé
        if booking_date < from_date:
            return False
        
        # Vérifier que la date ne dépasse pas la limite
        max_date = self.get_max_booking_date(from_date)
        return booking_date <= max_date
    
    def validate_booking_datetime(self, booking_datetime: datetime, from_datetime: Optional[datetime] = None) -> dict:
        """
        Valide une date/heure de réservation
        
        Args:
            booking_datetime: Date/heure de la réservation souhaitée
            from_datetime: Date/heure de référence (maintenant par défaut)
            
        Returns:
            Dictionnaire avec le résultat de la validation
        """
        if from_datetime is None:
            from_datetime = datetime.now()
        
        booking_date = booking_datetime.date()
        from_date = from_datetime.date()
        
        # Vérifier que la réservation n'est pas dans le passé
        if booking_datetime < from_datetime:
            return {
                "valid": False,
                "error": "La réservation ne peut pas être dans le passé",
                "error_code": "PAST_DATE",
                "booking_datetime": booking_datetime,
                "reference_datetime": from_datetime
            }
        
        # Vérifier la limite d'avance
        if not self.is_booking_date_allowed(booking_date, from_date):
            max_date = self.get_max_booking_date(from_date)
            return {
                "valid": False,
                "error": f"La réservation ne peut pas être effectuée plus de {self.MAX_BOOKING_ADVANCE_MONTHS} mois à l'avance",
                "error_code": "TOO_FAR_ADVANCE",
                "booking_date": booking_date,
                "max_allowed_date": max_date,
                "days_advance_limit": int(self.MAX_BOOKING_ADVANCE_MONTHS * 30)
            }
        
        return {
            "valid": True,
            "booking_datetime": booking_datetime,
            "max_allowed_date": self.get_max_booking_date(from_date),
            "days_until_booking": (booking_date - from_date).days
        }
    
    def get_booking_window_info(self, from_date: Optional[date] = None) -> dict:
        """
        Retourne les informations sur la fenêtre de réservation
        
        Args:
            from_date: Date de référence (aujourd'hui par défaut)
            
        Returns:
            Dictionnaire avec les informations de la fenêtre
        """
        if from_date is None:
            from_date = date.today()
        
        max_date = self.get_max_booking_date(from_date)
        days_advance = int(self.MAX_BOOKING_ADVANCE_MONTHS * 30)
        
        return {
            "current_date": from_date.isoformat(),
            "max_booking_date": max_date.isoformat(),
            "advance_limit_months": self.MAX_BOOKING_ADVANCE_MONTHS,
            "advance_limit_days": days_advance,
            "booking_window_description": f"Réservations possibles jusqu'au {max_date.strftime('%d/%m/%Y')}"
        }
    
    def filter_allowed_dates(self, dates: list[date], from_date: Optional[date] = None) -> list[date]:
        """
        Filtre une liste de dates pour ne garder que celles autorisées
        
        Args:
            dates: Liste des dates à filtrer
            from_date: Date de référence (aujourd'hui par défaut)
            
        Returns:
            Liste des dates autorisées
        """
        if from_date is None:
            from_date = date.today()
        
        max_date = self.get_max_booking_date(from_date)
        
        return [
            d for d in dates 
            if d >= from_date and d <= max_date
        ]
    
    def get_days_until_limit(self, target_date: date, from_date: Optional[date] = None) -> int:
        """
        Calcule le nombre de jours entre une date cible et la limite de réservation
        
        Args:
            target_date: Date cible
            from_date: Date de référence (aujourd'hui par défaut)
            
        Returns:
            Nombre de jours (positif si dans la limite, négatif si au-delà)
        """
        if from_date is None:
            from_date = date.today()
        
        max_date = self.get_max_booking_date(from_date)
        return (max_date - target_date).days
    
    def is_booking_cancellation_allowed(self, booking: Booking) -> dict:
        """
        Vérifie si l'annulation d'une réservation est autorisée
        Note: Selon les règles métier, les annulations ne sont pas autorisées via le site web
        
        Args:
            booking: La réservation à annuler
            
        Returns:
            Dictionnaire avec le résultat de la vérification
        """
        return {
            "cancellation_allowed": False,
            "reason": "Les annulations ne sont pas autorisées via le site web",
            "contact_required": True,
            "contact_message": "Pour annuler votre réservation, veuillez contacter Doux ce Moman directement",
            "booking_id": booking.id,
            "booking_date": booking.start_datetime.date().isoformat()
        }
    
    def get_booking_policy_info(self) -> dict:
        """
        Retourne les informations sur la politique de réservation
        
        Returns:
            Dictionnaire avec les informations de politique
        """
        return {
            "advance_booking": {
                "max_months": self.MAX_BOOKING_ADVANCE_MONTHS,
                "max_days": int(self.MAX_BOOKING_ADVANCE_MONTHS * 30),
                "description": f"Réservations possibles jusqu'à {self.MAX_BOOKING_ADVANCE_MONTHS} mois à l'avance"
            },
            "cancellation": {
                "online_cancellation_allowed": False,
                "contact_required": True,
                "policy": "Les annulations ne sont pas autorisées via le site web. Contactez Doux ce Moman directement."
            },
            "modification": {
                "online_modification_allowed": False,
                "contact_required": True,
                "policy": "Les modifications ne sont pas autorisées via le site web. Contactez Doux ce Moman directement."
            }
        }
