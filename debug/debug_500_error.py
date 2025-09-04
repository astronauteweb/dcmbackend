#!/usr/bin/env python3
"""
Debug de l'erreur 500 lors de la création de booking
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models import Service, Practitioner, Booking
from app.booking_service import BookingService
from app.availability_service import AvailabilityService

def debug_500_error():
    db = SessionLocal()
    
    try:
        print("=== DEBUG ERREUR 500 BOOKING ===\n")
        
        # Simuler exactement la requête qui échoue
        service_id = 1
        start_time_iso = "2025-09-02T10:00:00.000Z"  # Lundi 10h
        customer_name = "julien"
        customer_email = "tonodu25115@hotmail.fr"
        customer_phone = "0690455275"
        notes = "test"
        
        print(f"Service ID: {service_id}")
        print(f"Start time ISO: {start_time_iso}")
        print(f"Customer: {customer_name} ({customer_email})")
        
        # Parser comme le fait le backend
        start_time = datetime.fromisoformat(start_time_iso.replace('Z', '+00:00'))
        if start_time.tzinfo is not None:
            start_time = start_time.replace(tzinfo=None)
        
        print(f"Parsed start time: {start_time}")
        print(f"Date: {start_time.date()}, Weekday: {start_time.weekday()}")
        
        # Vérifier le service
        service = db.query(Service).filter(Service.id == service_id).first()
        if not service:
            print("❌ Service non trouvé")
            return
        
        print(f"Service: {service.name} ({service.duration_minutes}min)")
        end_time = start_time + timedelta(minutes=service.duration_minutes)
        print(f"End time: {end_time}")
        
        # Vérifier les praticiens
        practitioners = db.query(Practitioner).filter(Practitioner.is_active == True).all()
        print(f"Praticiens actifs: {len(practitioners)}")
        for p in practitioners:
            print(f"  - {p.name} (ID: {p.id})")
        
        # Vérifier les disponibilités
        availability_service = AvailabilityService(db)
        for p in practitioners:
            effective = availability_service.get_effective_availability_for_date(p.id, start_time.date())
            print(f"Disponibilités {p.name}: {len(effective)}")
            for avail in effective:
                covers = avail.start_datetime <= start_time and avail.end_datetime >= end_time
                print(f"  - {avail.start_datetime.strftime('%H:%M')}-{avail.end_datetime.strftime('%H:%M')}: {'✅' if covers else '❌'}")
        
        # Test assignation
        booking_service = BookingService(db)
        print(f"\n=== TEST ASSIGNATION ===")
        
        try:
            assigned = booking_service.assign_practitioners_for_booking(
                service_id, start_time, end_time
            )
            print(f"Praticiens assignés: {assigned}")
            
            if not assigned:
                print("❌ Aucun praticien assigné - c'est ça le problème")
                return
            
            # Test création booking complète
            print(f"\n=== TEST CRÉATION BOOKING ===")
            
            # Créer la réservation exactement comme dans le router
            from app.models import BookingStatus
            new_booking = Booking(
                service_id=service_id,
                start_datetime=start_time,
                end_datetime=end_time,
                status=BookingStatus.CONFIRMED,  # Utiliser l'enum comme dans l'API
                customer_name=customer_name,
                customer_email=customer_email,
                customer_phone=customer_phone,
                notes=notes,
                created_at=datetime.utcnow()
            )
            
            print("Booking object créé")
            
            db.add(new_booking)
            db.flush()
            print(f"Booking ajouté avec ID: {new_booking.id}")
            
            # Assigner les praticiens
            practitioners_objs = db.query(Practitioner).filter(
                Practitioner.id.in_(assigned)
            ).all()
            new_booking.practitioners = practitioners_objs
            print(f"Praticiens assignés: {[p.name for p in practitioners_objs]}")
            
            db.commit()
            db.refresh(new_booking)
            
            # Test de la création de BookingResponse comme dans l'API
            print(f"\n=== TEST BOOKING RESPONSE ===")
            from app.schemas import BookingResponse, PractitionerInfo
            
            try:
                response = BookingResponse(
                    id=new_booking.id,
                    service_id=new_booking.service_id,
                    start_time=new_booking.start_datetime.isoformat(),
                    end_time=new_booking.end_datetime.isoformat(),
                    status=new_booking.status.value,
                    customer_name=new_booking.customer_name,
                    customer_email=new_booking.customer_email,
                    customer_phone=new_booking.customer_phone,
                    notes=new_booking.notes,
                    created_at=new_booking.created_at.isoformat(),
                    practitioners=[PractitionerInfo(id=p.id, name=p.name) for p in new_booking.practitioners]
                )
                print("✅ BookingResponse créé avec succès!")
                print(f"Response: {response}")
            except Exception as e:
                print(f"❌ Erreur BookingResponse: {e}")
                import traceback
                traceback.print_exc()
            
            print("✅ Booking créé avec succès!")
            
        except Exception as e:
            db.rollback()
            print(f"❌ Erreur lors de la création: {e}")
            import traceback
            traceback.print_exc()
        
    except Exception as e:
        print(f"❌ Erreur générale: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    debug_500_error()