"""
Service pour la gestion des contraintes de salles
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models import Room, Service, Booking, RoomType


class RoomService:
    """Service pour gérer les contraintes et disponibilités des salles"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_available_rooms_for_service(
        self, 
        service: Service, 
        start_datetime: datetime, 
        end_datetime: datetime
    ) -> List[Room]:
        """
        Retourne les salles disponibles pour un service donné sur un créneau
        
        Args:
            service: Le service à réserver
            start_datetime: Début du créneau
            end_datetime: Fin du créneau
            
        Returns:
            Liste des salles disponibles
        """
        # Récupérer toutes les salles du type requis
        rooms_query = self.db.query(Room).filter(
            Room.room_type == service.room_type_required,
            Room.is_active == True
        )
        
        available_rooms = []
        
        for room in rooms_query:
            if self.is_room_available(room, start_datetime, end_datetime):
                available_rooms.append(room)
        
        return available_rooms
    
    def is_room_available_for_service(
        self, 
        service: Service, 
        start_datetime: datetime, 
        end_datetime: datetime
    ) -> bool:
        """
        Vérifie si une salle est disponible pour un service donné
        
        Args:
            service: Le service à réserver
            start_datetime: Début du créneau
            end_datetime: Fin du créneau
            
        Returns:
            True si une salle est disponible, False sinon
        """
        available_rooms = self.get_available_rooms_for_service(
            service, start_datetime, end_datetime
        )
        return len(available_rooms) > 0
    
    def is_room_available(
        self, 
        room: Room, 
        start_datetime: datetime, 
        end_datetime: datetime
    ) -> bool:
        """
        Vérifie si une salle spécifique est disponible sur un créneau
        
        Args:
            room: La salle à vérifier
            start_datetime: Début du créneau
            end_datetime: Fin du créneau
            
        Returns:
            True si la salle est disponible, False sinon
        """
        # Vérifier les réservations existantes qui chevauchent
        overlapping_bookings = self.db.query(Booking).filter(
            Booking.room_id == room.id,
            Booking.status != "canceled",
            or_(
                # Réservation commence pendant notre créneau
                and_(
                    Booking.start_datetime >= start_datetime,
                    Booking.start_datetime < end_datetime
                ),
                # Réservation finit pendant notre créneau
                and_(
                    Booking.end_datetime > start_datetime,
                    Booking.end_datetime <= end_datetime
                ),
                # Réservation englobe notre créneau
                and_(
                    Booking.start_datetime <= start_datetime,
                    Booking.end_datetime >= end_datetime
                )
            )
        ).first()
        
        return overlapping_bookings is None
    
    def assign_room_to_booking(
        self, 
        booking: Booking, 
        service: Service
    ) -> Optional[Room]:
        """
        Assigne automatiquement une salle à une réservation
        
        Args:
            booking: La réservation
            service: Le service réservé
            
        Returns:
            La salle assignée ou None si aucune disponible
        """
        available_rooms = self.get_available_rooms_for_service(
            service, booking.start_datetime, booking.end_datetime
        )
        
        if available_rooms:
            # Prendre la première salle disponible
            assigned_room = available_rooms[0]
            booking.room_id = assigned_room.id
            self.db.commit()
            return assigned_room
        
        return None
    
    def get_room_conflicts(
        self, 
        service: Service, 
        start_datetime: datetime, 
        end_datetime: datetime
    ) -> List[Booking]:
        """
        Retourne les réservations en conflit pour un service sur un créneau
        
        Args:
            service: Le service à vérifier
            start_datetime: Début du créneau
            end_datetime: Fin du créneau
            
        Returns:
            Liste des réservations en conflit
        """
        # Récupérer les salles du type requis
        room_ids = self.db.query(Room.id).filter(
            Room.room_type == service.room_type_required,
            Room.is_active == True
        ).subquery()
        
        # Trouver les réservations qui chevauchent
        conflicts = self.db.query(Booking).filter(
            Booking.room_id.in_(room_ids),
            Booking.status != "canceled",
            or_(
                and_(
                    Booking.start_datetime >= start_datetime,
                    Booking.start_datetime < end_datetime
                ),
                and_(
                    Booking.end_datetime > start_datetime,
                    Booking.end_datetime <= end_datetime
                ),
                and_(
                    Booking.start_datetime <= start_datetime,
                    Booking.end_datetime >= end_datetime
                )
            )
        ).all()
        
        return conflicts
