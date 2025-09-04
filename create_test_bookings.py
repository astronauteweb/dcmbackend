#!/usr/bin/env python3
"""
Script pour créer des réservations de test
"""

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Booking, BookingStatus, Service, Practitioner

def create_test_bookings():
    """Créer quelques réservations de test"""
    db = SessionLocal()
    
    try:
        # Récupérer les services et praticiens
        services = db.query(Service).all()
        practitioners = db.query(Practitioner).all()
        
        if not services or not practitioners:
            print("❌ Pas de services ou praticiens trouvés")
            return
        
        # Créer des réservations de test pour aujourd'hui et demain
        base_date = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        
        test_bookings = [
            {
                "service": services[0],  # Premier service
                "start": base_date,
                "customer_name": "Marie Dupont",
                "customer_email": "marie.dupont@email.com",
                "customer_phone": "0123456789",
                "notes": "Première grossesse"
            },
            {
                "service": services[1] if len(services) > 1 else services[0],
                "start": base_date + timedelta(hours=2),
                "customer_name": "Sophie Martin",
                "customer_email": "sophie.martin@email.com", 
                "customer_phone": "0987654321",
                "notes": "Bébé de 8 mois"
            },
            {
                "service": services[2] if len(services) > 2 else services[0],
                "start": base_date + timedelta(days=1, hours=1),
                "customer_name": "Julie Moreau",
                "customer_email": "julie.moreau@email.com",
                "customer_phone": "0147258369",
                "notes": "Rendez-vous duo avec sa sœur"
            }
        ]
        
        created_count = 0
        for booking_data in test_bookings:
            service = booking_data["service"]
            start_time = booking_data["start"]
            end_time = start_time + timedelta(minutes=service.duration_minutes)
            
            # Créer la réservation
            booking = Booking(
                service_id=service.id,
                start_datetime=start_time,
                end_datetime=end_time,
                status=BookingStatus.CONFIRMED,
                customer_name=booking_data["customer_name"],
                customer_email=booking_data["customer_email"],
                customer_phone=booking_data["customer_phone"],
                notes=booking_data["notes"],
                created_at=datetime.now()
            )
            
            db.add(booking)
            db.flush()  # Pour obtenir l'ID
            
            # Assigner le premier praticien disponible
            booking.practitioners = [practitioners[0]]
            
            created_count += 1
        
        db.commit()
        print(f"✅ {created_count} réservations de test créées avec succès!")
        
        # Afficher les réservations créées
        all_bookings = db.query(Booking).all()
        print(f"📋 Total réservations en base: {len(all_bookings)}")
        
        for booking in all_bookings:
            print(f"  - {booking.customer_name}: {booking.service.name} le {booking.start_datetime.strftime('%d/%m/%Y à %H:%M')}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("🔄 Création de réservations de test...")
    create_test_bookings()
