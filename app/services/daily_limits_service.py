"""
Service pour la gestion des limites quotidiennes de réservations
"""

from typing import Dict, List, Optional
from datetime import datetime, date, time, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, func

from app.models import Booking, Service, Practitioner


class DailyLimitsService:
    """Service pour gérer les limites quotidiennes de réservations"""
    
    # Limites par type de service
    SPA_BABY_DAILY_LIMIT = 3
    MASSAGE_DAILY_LIMIT = 4
    
    # Services concernés par les limites
    SPA_BABY_SERVICES = ["Spa bébé"]
    MASSAGE_SERVICES = ["Massage prénatal", "Massage duo prénatal", "Massage de la femme enceinte"]
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_daily_bookings_count(self, target_date: date, service_names: List[str]) -> int:
        """
        Compte le nombre de réservations pour des services donnés à une date donnée
        
        Args:
            target_date: Date à vérifier
            service_names: Liste des noms de services à compter
            
        Returns:
            Nombre de réservations confirmées pour ces services
        """
        # Début et fin de la journée
        start_datetime = datetime.combine(target_date, time.min)
        end_datetime = datetime.combine(target_date, time.max)
        
        # Compter les réservations confirmées pour ces services
        count = self.db.query(Booking).join(Service).filter(
            and_(
                Booking.start_datetime >= start_datetime,
                Booking.start_datetime <= end_datetime,
                Booking.status == "confirmed",
                Service.name.in_(service_names)
            )
        ).count()
        
        return count
    
    def get_spa_baby_daily_count(self, target_date: date) -> int:
        """
        Compte le nombre de spa bébé réservés pour une date donnée
        
        Args:
            target_date: Date à vérifier
            
        Returns:
            Nombre de spa bébé confirmés
        """
        return self.get_daily_bookings_count(target_date, self.SPA_BABY_SERVICES)
    
    def get_massage_daily_count(self, target_date: date) -> int:
        """
        Compte le nombre de massages réservés pour une date donnée
        
        Args:
            target_date: Date à vérifier
            
        Returns:
            Nombre de massages confirmés
        """
        return self.get_daily_bookings_count(target_date, self.MASSAGE_SERVICES)
    
    def can_book_spa_baby(self, target_date: date) -> bool:
        """
        Vérifie si on peut encore réserver un spa bébé pour une date donnée
        
        Args:
            target_date: Date à vérifier
            
        Returns:
            True si la limite n'est pas atteinte
        """
        current_count = self.get_spa_baby_daily_count(target_date)
        return current_count < self.SPA_BABY_DAILY_LIMIT
    
    def can_book_massage(self, target_date: date) -> bool:
        """
        Vérifie si on peut encore réserver un massage pour une date donnée
        
        Args:
            target_date: Date à vérifier
            
        Returns:
            True si la limite n'est pas atteinte
        """
        current_count = self.get_massage_daily_count(target_date)
        return current_count < self.MASSAGE_DAILY_LIMIT
    
    def get_massage_distribution_by_practitioner(self, target_date: date) -> Dict[int, int]:
        """
        Retourne la répartition des massages par praticien pour une date donnée
        
        Args:
            target_date: Date à analyser
            
        Returns:
            Dictionnaire {practitioner_id: nombre_massages}
        """
        start_datetime = datetime.combine(target_date, time.min)
        end_datetime = datetime.combine(target_date, time.max)
        
        # Requête pour compter les massages par praticien via la table d'association
        from app.models import booking_practitioners
        results = self.db.query(
            booking_practitioners.c.practitioner_id,
            func.count(Booking.id).label('count')
        ).join(Booking, booking_practitioners.c.booking_id == Booking.id)\
         .join(Service).filter(
            and_(
                Booking.start_datetime >= start_datetime,
                Booking.start_datetime <= end_datetime,
                Booking.status == "confirmed",
                Service.name.in_(self.MASSAGE_SERVICES)
            )
        ).group_by(booking_practitioners.c.practitioner_id).all()
        
        return {result.practitioner_id: result.count for result in results}
    
    def get_preferred_practitioner_for_massage(self, target_date: date) -> Optional[int]:
        """
        Retourne le praticien préféré pour un nouveau massage (celui qui en a le moins)
        
        Args:
            target_date: Date pour laquelle réserver
            
        Returns:
            ID du praticien préféré ou None si limite atteinte
        """
        if not self.can_book_massage(target_date):
            return None
        
        distribution = self.get_massage_distribution_by_practitioner(target_date)
        
        # Récupérer tous les praticiens actifs
        active_practitioners = self.db.query(Practitioner).filter(
            Practitioner.is_active == True
        ).all()
        
        if not active_practitioners:
            return None
        
        # Trouver le praticien avec le moins de massages
        min_count = float('inf')
        preferred_practitioner_id = None
        
        for practitioner in active_practitioners:
            current_count = distribution.get(practitioner.id, 0)
            if current_count < min_count:
                min_count = current_count
                preferred_practitioner_id = practitioner.id
        
        # Vérifier que ce praticien n'a pas déjà atteint sa limite individuelle (2 massages)
        if min_count >= 2:
            return None
        
        return preferred_practitioner_id
    
    def check_service_daily_limit(self, service_name: str, target_date: date) -> Dict:
        """
        Vérifie les limites quotidiennes pour un service donné
        
        Args:
            service_name: Nom du service
            target_date: Date à vérifier
            
        Returns:
            Dictionnaire avec les informations de limite
        """
        if service_name in self.SPA_BABY_SERVICES:
            current_count = self.get_spa_baby_daily_count(target_date)
            return {
                "service_type": "spa_baby",
                "current_count": current_count,
                "daily_limit": self.SPA_BABY_DAILY_LIMIT,
                "can_book": current_count < self.SPA_BABY_DAILY_LIMIT,
                "remaining_slots": max(0, self.SPA_BABY_DAILY_LIMIT - current_count)
            }
        
        elif service_name in self.MASSAGE_SERVICES:
            current_count = self.get_massage_daily_count(target_date)
            distribution = self.get_massage_distribution_by_practitioner(target_date)
            preferred_practitioner = self.get_preferred_practitioner_for_massage(target_date)
            
            return {
                "service_type": "massage",
                "current_count": current_count,
                "daily_limit": self.MASSAGE_DAILY_LIMIT,
                "can_book": current_count < self.MASSAGE_DAILY_LIMIT,
                "remaining_slots": max(0, self.MASSAGE_DAILY_LIMIT - current_count),
                "distribution_by_practitioner": distribution,
                "preferred_practitioner_id": preferred_practitioner
            }
        
        else:
            # Service sans limite quotidienne
            return {
                "service_type": "unlimited",
                "current_count": 0,
                "daily_limit": None,
                "can_book": True,
                "remaining_slots": None
            }
    
    def get_daily_limits_summary(self, target_date: date) -> Dict:
        """
        Retourne un résumé complet des limites quotidiennes pour une date donnée
        
        Args:
            target_date: Date à analyser
            
        Returns:
            Dictionnaire avec le résumé complet
        """
        spa_baby_count = self.get_spa_baby_daily_count(target_date)
        massage_count = self.get_massage_daily_count(target_date)
        massage_distribution = self.get_massage_distribution_by_practitioner(target_date)
        
        return {
            "date": target_date.isoformat(),
            "spa_baby": {
                "current_count": spa_baby_count,
                "daily_limit": self.SPA_BABY_DAILY_LIMIT,
                "can_book": spa_baby_count < self.SPA_BABY_DAILY_LIMIT,
                "remaining_slots": max(0, self.SPA_BABY_DAILY_LIMIT - spa_baby_count)
            },
            "massage": {
                "current_count": massage_count,
                "daily_limit": self.MASSAGE_DAILY_LIMIT,
                "can_book": massage_count < self.MASSAGE_DAILY_LIMIT,
                "remaining_slots": max(0, self.MASSAGE_DAILY_LIMIT - massage_count),
                "distribution_by_practitioner": massage_distribution,
                "preferred_practitioner_id": self.get_preferred_practitioner_for_massage(target_date)
            }
        }
