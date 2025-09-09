"""
Script de debug pour identifier pourquoi les bookings ne bloquent pas les créneaux.
"""
import requests
from datetime import datetime, date

BASE_URL = "http://localhost:8000"

def debug_booking_issue():
    print("🔍 DEBUG - Problème de booking qui ne bloque pas les créneaux\n")
    
    # 1. Vérifier les services
    print("1️⃣ Services disponibles:")
    try:
        services = requests.get(f"{BASE_URL}/api/services").json()
        for service in services:
            print(f"   - {service['name']} (ID: {service['id']}, Praticiens requis: {service['requires_practitioners']})")
            print(f"     Durée: {service['duration_minutes']}min, Buffers: {service['buffer_before_minutes']}/{service['buffer_after_minutes']}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # 2. Vérifier les praticiens
    print("\n2️⃣ Praticiens disponibles:")
    try:
        practitioners = requests.get(f"{BASE_URL}/api/practitioners").json()
        for p in practitioners:
            print(f"   - {p['name']} (ID: {p['id']}, Actif: {p['is_active']})")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # 3. Vérifier les bookings existants
    print("\n3️⃣ Bookings existants:")
    try:
        bookings = requests.get(f"{BASE_URL}/api/bookings").json()
        print(f"   Total: {len(bookings)} réservations")
        for booking in bookings[:5]:  # Afficher les 5 premiers
            print(f"   - ID {booking['id']}: {booking['start_time']} ({booking['status']})")
            print(f"     Client: {booking['customer_name']}, Service: {booking['service_id']}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # 4. Vérifier les disponibilités pour aujourd'hui
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"\n4️⃣ Disponibilités pour {today}:")
    try:
        for p_id in [1, 2]:  # Tester les praticiens 1 et 2
            availabilities = requests.get(f"{BASE_URL}/api/practitioners/{p_id}/availability?date={today}").json()
            print(f"   Praticien {p_id}: {len(availabilities)} disponibilités")
            for avail in availabilities:
                start = datetime.fromisoformat(avail['start_datetime']).strftime("%H:%M")
                end = datetime.fromisoformat(avail['end_datetime']).strftime("%H:%M")
                print(f"     - {start}-{end} ({avail['type']}, Récurrent: {avail['is_recurring']})")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # 5. Tester les créneaux pour un service
    print(f"\n5️⃣ Créneaux disponibles pour le service 1 le {today}:")
    try:
        slots = requests.get(f"{BASE_URL}/api/slots?service_id=1&date={today}").json()
        print(f"   Total: {len(slots)} créneaux")
        if slots:
            print(f"   Premier: {slots[0]['start_time']}")
            print(f"   Dernier: {slots[-1]['start_time']}")
            
            # Afficher quelques créneaux autour de 10h
            print("   Créneaux 9h-12h:")
            for slot in slots:
                slot_time = datetime.fromisoformat(slot['start_time'])
                if 9 <= slot_time.hour < 12:
                    print(f"     - {slot_time.strftime('%H:%M')}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # 6. Créer un booking de test et vérifier l'impact
    print(f"\n6️⃣ Test de création de booking:")
    try:
        # Créer un booking à 14h (moins de risque de conflit)
        test_booking = {
            "service_id": 1,
            "start_time": f"{today}T14:00:00",
            "customer_name": "Test Debug",
            "customer_email": "debug@test.com",
            "customer_phone": "+33123456789",
            "notes": "Booking de test pour debug"
        }
        
        # Vérifier les créneaux AVANT
        slots_before = requests.get(f"{BASE_URL}/api/slots?service_id=1&date={today}").json()
        slots_14h_before = [s for s in slots_before if datetime.fromisoformat(s['start_time']).hour == 14]
        print(f"   Créneaux 14h AVANT: {len(slots_14h_before)}")
        
        # Créer le booking
        response = requests.post(f"{BASE_URL}/api/bookings", json=test_booking)
        if response.status_code == 200:
            booking_created = response.json()
            print(f"   ✅ Booking créé: ID {booking_created['id']}")
            
            # Vérifier les créneaux APRÈS
            slots_after = requests.get(f"{BASE_URL}/api/slots?service_id=1&date={today}").json()
            slots_14h_after = [s for s in slots_after if datetime.fromisoformat(s['start_time']).hour == 14]
            print(f"   Créneaux 14h APRÈS: {len(slots_14h_after)}")
            
            if len(slots_14h_after) < len(slots_14h_before):
                print(f"   ✅ Correct: Le créneau a été bloqué")
            else:
                print(f"   ❌ BUG: Le créneau n'a pas été bloqué!")
        else:
            print(f"   ❌ Erreur création booking: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"   ❌ Erreur: {e}")

if __name__ == "__main__":
    debug_booking_issue()
