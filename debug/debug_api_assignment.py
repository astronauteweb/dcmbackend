"""
Debug rapide pour vérifier l'assignation des praticiens via l'API
"""
import requests
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_booking_assignment():
    print("🔍 Test assignation praticiens via API")
    
    # 1. Créer un booking
    today = datetime.now().strftime("%Y-%m-%d")
    booking_data = {
        "service_id": 1,
        "start_time": f"{today}T15:30:00",
        "customer_name": "Test Assignment",
        "customer_email": "test@assignment.com",
        "customer_phone": "+33123456789"
    }
    
    print(f"📝 Création booking: {booking_data['start_time']}")
    
    try:
        response = requests.post(f"{BASE_URL}/api/bookings", json=booking_data)
        
        if response.status_code == 200:
            booking = response.json()
            print(f"✅ Booking créé: ID {booking['id']}")
            
            # 2. Vérifier le booking créé
            booking_detail = requests.get(f"{BASE_URL}/api/bookings/{booking['id']}")
            
            if booking_detail.status_code == 200:
                detail = booking_detail.json()
                print(f"📋 Détails du booking:")
                print(f"   - ID: {detail['id']}")
                print(f"   - Service: {detail['service_id']}")
                print(f"   - Horaire: {detail['start_time']} - {detail['end_time']}")
                print(f"   - Client: {detail['customer_name']}")
                
                # 3. Vérifier les praticiens assignés via la base
                print(f"\n🔍 Vérification en base de données...")
                
                # Requête directe pour voir les assignations
                import sqlite3
                conn = sqlite3.connect('reservations.db')
                cursor = conn.cursor()
                
                # Vérifier le booking
                cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking['id'],))
                booking_row = cursor.fetchone()
                print(f"   Booking en base: {booking_row is not None}")
                
                # Vérifier les assignations
                cursor.execute("""
                    SELECT bp.booking_id, bp.practitioner_id, p.name 
                    FROM booking_practitioners bp 
                    JOIN practitioners p ON bp.practitioner_id = p.id 
                    WHERE bp.booking_id = ?
                """, (booking['id'],))
                
                assignments = cursor.fetchall()
                print(f"   Praticiens assignés: {len(assignments)}")
                
                if assignments:
                    for booking_id, practitioner_id, name in assignments:
                        print(f"     - {name} (ID: {practitioner_id})")
                else:
                    print(f"   ❌ PROBLÈME: Aucun praticien assigné!")
                
                conn.close()
                
            else:
                print(f"❌ Erreur récupération détails: {booking_detail.status_code}")
                
        else:
            print(f"❌ Erreur création: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Erreur: {e}")

if __name__ == "__main__":
    test_booking_assignment()
