"""
Test rapide pour vérifier les corrections des créneaux
"""
import requests
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_slots():
    today = datetime.now().strftime("%Y-%m-%d")
    
    print(f"🔍 Test créneaux pour {today}")
    
    # 1. Vérifier les créneaux AVANT booking
    slots_before = requests.get(f"{BASE_URL}/api/slots?service_id=1&date={today}").json()
    print(f"📅 Créneaux AVANT: {len(slots_before)}")
    
    for slot in slots_before[:10]:  # Afficher les 10 premiers
        time = datetime.fromisoformat(slot['start_time']).strftime('%H:%M')
        print(f"   - {time}")
    
    # 2. Créer un booking à 14h
    booking_data = {
        "service_id": 1,
        "start_time": f"{today}T14:00:00",
        "customer_name": "Test Slots",
        "customer_email": "slots@test.com",
        "customer_phone": "+33123456789"
    }
    
    response = requests.post(f"{BASE_URL}/api/bookings", json=booking_data)
    if response.status_code == 200:
        booking = response.json()
        print(f"\n✅ Booking créé à 14h (ID: {booking['id']})")
        
        # 3. Vérifier les créneaux APRÈS
        slots_after = requests.get(f"{BASE_URL}/api/slots?service_id=1&date={today}").json()
        print(f"📅 Créneaux APRÈS: {len(slots_after)}")
        
        # Vérifier créneaux matinaux
        morning_before = [s for s in slots_before if datetime.fromisoformat(s['start_time']).hour < 14]
        morning_after = [s for s in slots_after if datetime.fromisoformat(s['start_time']).hour < 14]
        
        print(f"\n🌅 Créneaux matinaux:")
        print(f"   AVANT: {len(morning_before)}")
        print(f"   APRÈS: {len(morning_after)}")
        
        if len(morning_after) == len(morning_before):
            print(f"   ✅ OK: Créneaux matinaux préservés")
        else:
            print(f"   ❌ BUG: {len(morning_before) - len(morning_after)} créneaux perdus")
        
        # Vérifier que 14h n'est plus disponible
        slot_14h = [s for s in slots_after if datetime.fromisoformat(s['start_time']).hour == 14]
        if not slot_14h:
            print(f"   ✅ OK: Créneau 14h correctement bloqué")
        else:
            print(f"   ❌ BUG: Créneau 14h encore disponible")
            
    else:
        print(f"❌ Erreur création booking: {response.status_code}")

if __name__ == "__main__":
    test_slots()
