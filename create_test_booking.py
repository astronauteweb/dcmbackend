"""
Script pour créer une réservation de test avec un PaymentIntent Stripe valide
pour tester la révocation de paiement.
"""

from app.core.database import SessionLocal
from app.models import Booking, BookingStatus, Service, Practitioner
from datetime import datetime, timedelta
import stripe
from app.core.config import settings

stripe.api_key = settings.stripe_secret_key

def create_test_booking_with_payment():
    """Crée une réservation de test avec un vrai PaymentIntent Stripe"""
    
    db = SessionLocal()
    
    try:
        # 1. Récupérer un service
        service = db.query(Service).first()
        if not service:
            print("❌ Aucun service trouvé dans la base de données")
            return None
        
        print(f"✅ Service trouvé : {service.name} ({service.price}€)")
        
        # 2. Créer un PaymentIntent Stripe
        print("\n📡 Création du PaymentIntent Stripe...")
        payment_intent = stripe.PaymentIntent.create(
            amount=int(service.price),  # en centimes
            currency="eur",
            automatic_payment_methods={"enabled": True},
            description=f"TEST - Réservation {service.name}",
            metadata={
                "type": "booking",
                "service_id": str(service.id),
                "test": "true"
            }
        )
        
        print(f"✅ PaymentIntent créé : {payment_intent.id}")
        
        # 3. Confirmer le paiement avec une carte de test
        print("\n💳 Confirmation du paiement avec carte de test...")
        confirmed_intent = stripe.PaymentIntent.confirm(
            payment_intent.id,
            payment_method="pm_card_visa",  # Carte de test Visa
            return_url="http://localhost:5173"  # Requis mais pas utilisé en test
        )
        
        print(f"✅ Paiement confirmé : {confirmed_intent.status}")
        
        # 4. Créer la réservation dans la base
        print("\n📝 Création de la réservation dans la base...")
        booking = Booking(
            service_id=service.id,
            start_datetime=datetime.now() + timedelta(days=7),
            end_datetime=datetime.now() + timedelta(days=7, hours=1),
            status=BookingStatus.CONFIRMED,
            customer_name="Jean Test",
            customer_email="test@example.com",
            customer_phone="0600000000",
            stripe_payment_intent_id=payment_intent.id,
            payment_status="paid",
            amount_paid_cents=int(service.price),
            created_at=datetime.now()
        )
        
        db.add(booking)
        db.commit()
        db.refresh(booking)
        
        print(f"✅ Réservation créée : ID #{booking.id}")
        print(f"\n🎯 PaymentIntent ID : {payment_intent.id}")
        print(f"🎯 Booking ID : {booking.id}")
        
        print("\n" + "=" * 60)
        print("📋 ÉTAPES SUIVANTES :")
        print("=" * 60)
        print(f"\n1. Annuler le paiement avec Stripe CLI :")
        print(f"   stripe payment_intents cancel {payment_intent.id}")
        print(f"\n2. OU utiliser le Dashboard Stripe :")
        print(f"   https://dashboard.stripe.com/test/payments/{payment_intent.id}")
        print(f"\n3. Vérifier les notifications :")
        print(f"   http://localhost:8000/api/backoffice/notifications/")
        print(f"\n4. Vérifier la réservation :")
        print(f"   SELECT * FROM bookings WHERE id = {booking.id};")
        
        return {
            "booking_id": booking.id,
            "payment_intent_id": payment_intent.id,
            "service_name": service.name,
            "amount": service.price / 100
        }
        
    except Exception as e:
        print(f"❌ Erreur : {e}")
        db.rollback()
        return None
    finally:
        db.close()


if __name__ == "__main__":
    print("=" * 60)
    print("🧪 CRÉATION D'UNE RÉSERVATION DE TEST")
    print("=" * 60)
    print("\n⚠️  Ce script va :")
    print("   1. Créer un PaymentIntent Stripe en mode TEST")
    print("   2. Confirmer le paiement avec une carte de test")
    print("   3. Créer une réservation dans la base avec status 'paid'")
    print("   4. Vous pourrez ensuite annuler le paiement pour tester la révocation")
    
    response = input("\nContinuer ? (oui/non) : ")
    
    if response.lower() in ['oui', 'o', 'y', 'yes']:
        result = create_test_booking_with_payment()
        if result:
            print("\n✅ Test prêt !")
    else:
        print("Annulé.")
