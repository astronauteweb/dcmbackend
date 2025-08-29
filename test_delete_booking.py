"""
Test pour vérifier la suppression de bookings
"""
import requests
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_delete_booking():
    print("🗑️ Test suppression de bookings")
    
    # 1. Lister les bookings existants
    try:
        bookings = requests.get(f"{BASE_URL}/api/bookings").json()
        print(f"📋 Bookings existants: {len(bookings)}")
        
        if bookings:
            for booking in bookings[:5]:  # Afficher les 5 premiers
                print(f"   - ID {booking['id']}: {booking['customer_name']} ({booking['status']})")
                print(f"     Horaire: {booking['start_time']}")
        
        # 2. Tester la suppression du premier booking
        if bookings:
            booking_to_delete = bookings[0]
            booking_id = booking_to_delete['id']
            
            print(f"\n🎯 Test suppression booking ID {booking_id}")
            
            # Tentative de suppression
            delete_response = requests.delete(f"{BASE_URL}/api/bookings/{booking_id}")
            
            print(f"   Status code: {delete_response.status_code}")
            print(f"   Response: {delete_response.text}")
            
            if delete_response.status_code == 200:
                print(f"   ✅ Suppression réussie")
                
                # Vérifier que le booking est marqué comme canceled
                updated_booking = requests.get(f"{BASE_URL}/api/bookings/{booking_id}")
                if updated_booking.status_code == 200:
                    booking_data = updated_booking.json()
                    print(f"   Status après suppression: {booking_data['status']}")
                    
                    if booking_data['status'] == 'canceled':
                        print(f"   ✅ Booking correctement marqué comme canceled")
                    else:
                        print(f"   ❌ Booking status incorrect: {booking_data['status']}")
                else:
                    print(f"   ❌ Impossible de récupérer le booking après suppression")
                    
            else:
                print(f"   ❌ Erreur suppression: {delete_response.status_code}")
                print(f"   Détail: {delete_response.text}")
        
        # 3. Test suppression booking inexistant
        print(f"\n🎯 Test suppression booking inexistant (ID 99999)")
        fake_delete = requests.delete(f"{BASE_URL}/api/bookings/99999")
        print(f"   Status code: {fake_delete.status_code}")
        print(f"   Response: {fake_delete.text}")
        
        if fake_delete.status_code == 404:
            print(f"   ✅ Erreur 404 correcte pour booking inexistant")
        else:
            print(f"   ❌ Status code inattendu: {fake_delete.status_code}")
            
    except Exception as e:
        print(f"❌ Erreur: {e}")

if __name__ == "__main__":
    test_delete_booking()
