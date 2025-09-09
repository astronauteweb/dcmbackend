#!/usr/bin/env python3
"""
Script pour vérifier les réservations en base
"""

from app.core.database import SessionLocal
from app.models import Booking
from datetime import datetime

def check_bookings():
    """Vérifier les réservations en base"""
    db = SessionLocal()
    
    try:
        bookings = db.query(Booking).order_by(Booking.created_at.desc()).all()
        print(f"=== {len(bookings)} réservations en base ===")
        
        for i, booking in enumerate(bookings):
            print(f"{i+1}. {booking.customer_name}: {booking.service.name}")
            print(f"   Date: {booking.start_datetime.strftime('%d/%m/%Y à %H:%M')}")
            print(f"   Créé: {booking.created_at.strftime('%d/%m/%Y à %H:%M')}")
            print(f"   Statut: {booking.status.value}")
            print()
        
        # Chercher spécifiquement une réservation du 08/09
        target_date = datetime(2025, 9, 8)
        bookings_08_09 = [b for b in bookings if b.start_datetime.date() == target_date.date()]
        
        if bookings_08_09:
            print(f"=== Réservations du 08/09/2025 ===")
            for booking in bookings_08_09:
                print(f"- {booking.customer_name}: {booking.service.name} à {booking.start_datetime.strftime('%H:%M')}")
        else:
            print("❌ Aucune réservation trouvée pour le 08/09/2025")
            
    except Exception as e:
        print(f"Erreur: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    check_bookings()
