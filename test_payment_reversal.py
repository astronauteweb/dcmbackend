"""
Script de test pour simuler une révocation de paiement après validation

Usage:
    python test_payment_reversal.py <booking_id>

Ce script simule un webhook Stripe 'payment_intent.canceled' pour tester
la gestion des révocations de paiement critiques.
"""

import sys
import requests
import json

def test_payment_reversal(booking_id: int, base_url: str = "http://localhost:8000"):
    """
    Teste la révocation de paiement pour une réservation donnée
    
    Args:
        booking_id: ID de la réservation à tester
        base_url: URL du backend
    """
    
    # 1. Vérifier que la réservation existe et est payée
    print(f"\n🔍 Vérification de la réservation #{booking_id}...")
    
    # 2. Récupérer les détails de la réservation via l'API
    # (Nécessite d'ajouter un endpoint GET /api/bookings/{id} si absent)
    
    # 3. Simuler le webhook Stripe payment_intent.canceled
    webhook_payload = {
        "type": "payment_intent.canceled",
        "data": {
            "object": {
                "id": "pi_test_simulated",
                "status": "canceled",
                "cancellation_reason": "TEST - Révocation manuelle",
                "metadata": {
                    "type": "booking",
                    "booking_id": str(booking_id)
                }
            }
        }
    }
    
    print(f"📡 Envoi du webhook de test...")
    print(f"   URL: {base_url}/api/payments/webhook")
    
    response = requests.post(
        f"{base_url}/api/payments/webhook",
        json=webhook_payload,
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        print("✅ Webhook traité avec succès")
        print(f"   Réponse: {response.json()}")
        
        print("\n📋 Vérifications à faire :")
        print("   1. Vérifier que la notification CRITICAL a été créée")
        print("   2. Vérifier que booking.payment_status = 'canceled'")
        print("   3. Vérifier que booking.status = 'CANCELED'")
        print("   4. Vérifier les logs backend (message CRITICAL)")
        print("   5. Vérifier l'email envoyé au client")
        
        print("\n🔗 Liens utiles :")
        print(f"   - Notifications: {base_url}/api/backoffice/notifications/")
        print(f"   - Backend logs: Vérifier la console du serveur")
        
    else:
        print(f"❌ Erreur lors du traitement du webhook")
        print(f"   Status: {response.status_code}")
        print(f"   Réponse: {response.text}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_payment_reversal.py <booking_id>")
        print("\nExemple:")
        print("  python test_payment_reversal.py 42")
        sys.exit(1)
    
    try:
        booking_id = int(sys.argv[1])
        base_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
        
        print("=" * 60)
        print("🧪 TEST DE RÉVOCATION DE PAIEMENT")
        print("=" * 60)
        print(f"Booking ID: {booking_id}")
        print(f"Backend URL: {base_url}")
        
        # Avertissement
        print("\n⚠️  ATTENTION :")
        print("   Ce test va ANNULER la réservation et créer une notification CRITICAL")
        print("   Utilisez uniquement sur des données de test !")
        
        response = input("\nContinuer ? (oui/non) : ")
        
        if response.lower() in ['oui', 'o', 'y', 'yes']:
            test_payment_reversal(booking_id, base_url)
        else:
            print("Test annulé.")
            
    except ValueError:
        print("❌ Erreur : booking_id doit être un nombre entier")
        sys.exit(1)
