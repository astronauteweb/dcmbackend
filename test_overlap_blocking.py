"""
Script pour tester le blocage des créneaux chevauchants avec un service de 90 minutes
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_overlap_blocking():
    """Test que les créneaux chevauchants sont correctement bloqués"""
    
    print("🧪 Test du blocage des créneaux chevauchants")
    print("=" * 50)
    
    # 1. Vérifier les créneaux disponibles pour le service duo (90 min)
    print("\n1. Créneaux disponibles pour 'Massage prénatal duo' (90 min)")
    response = requests.get(f"{BASE_URL}/api/slots?service_id=2&date=2025-09-04")
    
    if response.status_code == 200:
        slots = response.json()
        print(f"✅ Créneaux trouvés: {len(slots)}")
        for i, slot in enumerate(slots[:5]):
            start = datetime.fromisoformat(slot['start_time'])
            end = datetime.fromisoformat(slot['end_time'])
            print(f"  {i+1}. {start.strftime('%H:%M')} → {end.strftime('%H:%M')}")
    else:
        print(f"❌ Erreur: {response.status_code} - {response.text}")
        return
    
    # 2. Créer une réservation de 09h00 à 10h30
    print("\n2. Création d'une réservation 09h00-10h30")
    booking_data = {
        "service_id": 2,
        "start_time": "2025-09-04T09:00:00",
        "customer_name": "Test Client",
        "customer_email": "test@example.com",
        "customer_phone": "0123456789",
        "notes": "Test chevauchement"
    }
    
    response = requests.post(f"{BASE_URL}/api/bookings", json=booking_data)
    
    if response.status_code == 200:
        booking = response.json()
        print(f"✅ Réservation créée: ID {booking['id']}")
        print(f"   Début: {booking['start_datetime']}")
        print(f"   Fin: {booking['end_datetime']}")
    else:
        print(f"❌ Erreur création: {response.status_code} - {response.text}")
        return
    
    # 3. Vérifier que les créneaux chevauchants sont bloqués
    print("\n3. Vérification des créneaux après réservation")
    response = requests.get(f"{BASE_URL}/api/slots?service_id=2&date=2025-09-04")
    
    if response.status_code == 200:
        slots_after = response.json()
        print(f"✅ Créneaux restants: {len(slots_after)}")
        
        # Vérifier qu'aucun créneau ne chevauche avec 09h00-10h30
        overlapping_slots = []
        for slot in slots_after:
            start = datetime.fromisoformat(slot['start_time'])
            end = datetime.fromisoformat(slot['end_time'])
            
            # Vérifier chevauchement avec 09h00-10h30
            booking_start = datetime(2025, 9, 4, 9, 0)
            booking_end = datetime(2025, 9, 4, 10, 30)
            
            if (start < booking_end and end > booking_start):
                overlapping_slots.append(f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}")
        
        if overlapping_slots:
            print(f"❌ Créneaux chevauchants trouvés: {overlapping_slots}")
        else:
            print("✅ Aucun créneau chevauchant - Blocage correct!")
            
        # Afficher les premiers créneaux disponibles
        print("\nPremiers créneaux disponibles:")
        for i, slot in enumerate(slots_after[:3]):
            start = datetime.fromisoformat(slot['start_time'])
            end = datetime.fromisoformat(slot['end_time'])
            print(f"  {i+1}. {start.strftime('%H:%M')} → {end.strftime('%H:%M')}")
    
    # 4. Tester spécifiquement le créneau 10h00 (qui devrait être bloqué)
    print("\n4. Test spécifique du créneau 10h00")
    test_booking = {
        "service_id": 2,
        "start_time": "2025-09-04T10:00:00",
        "customer_name": "Test Overlap",
        "customer_email": "overlap@example.com",
        "customer_phone": "0123456789"
    }
    
    response = requests.post(f"{BASE_URL}/api/bookings", json=test_booking)
    
    if response.status_code == 200:
        print("❌ Réservation 10h00 acceptée - Le blocage ne fonctionne pas!")
    else:
        print(f"✅ Réservation 10h00 refusée - Blocage correct!")
        print(f"   Erreur: {response.text}")

if __name__ == "__main__":
    test_overlap_blocking()
