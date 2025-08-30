"""
Script de debug pour diagnostiquer le problème des créneaux
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_slots_api():
    """Test l'API /api/slots"""
    print("=== Test API /api/slots ===")
    
    url = f"{BASE_URL}/api/slots"
    params = {
        "service_id": 1,
        "date": "2025-09-05"
    }
    
    try:
        response = requests.get(url, params=params)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            slots = response.json()
            print(f"✅ Créneaux trouvés: {len(slots)}")
            for slot in slots[:3]:
                print(f"  - {slot}")
        else:
            print(f"❌ Erreur: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print()

def test_practitioner_availabilities():
    """Test les disponibilités des praticiens"""
    print("=== Test Disponibilités Praticiens ===")
    
    for practitioner_id in [1, 2]:
        url = f"{BASE_URL}/api/practitioners/{practitioner_id}/availability/all"
        
        try:
            response = requests.get(url)
            print(f"Praticien {practitioner_id} - Status: {response.status_code}")
            
            if response.status_code == 200:
                availabilities = response.json()
                print(f"  ✅ Disponibilités: {len(availabilities)}")
                for avail in availabilities[:2]:
                    print(f"    - {avail['start_datetime']} → {avail['end_datetime']}")
            else:
                print(f"  ❌ Erreur: {response.text}")
                
        except Exception as e:
            print(f"  ❌ Exception: {str(e)}")
    
    print()

def test_services():
    """Test la liste des services"""
    print("=== Test Services ===")
    
    url = f"{BASE_URL}/api/services"
    
    try:
        response = requests.get(url)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            services = response.json()
            print(f"✅ Services trouvés: {len(services)}")
            for service in services[:3]:
                print(f"  - ID {service['id']}: {service['name']}")
        else:
            print(f"❌ Erreur: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print()

def test_practitioners():
    """Test la liste des praticiens"""
    print("=== Test Praticiens ===")
    
    url = f"{BASE_URL}/api/practitioners"
    
    try:
        response = requests.get(url)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            practitioners = response.json()
            print(f"✅ Praticiens trouvés: {len(practitioners)}")
            for pract in practitioners:
                print(f"  - ID {pract['id']}: {pract['name']}")
        else:
            print(f"❌ Erreur: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print()

if __name__ == "__main__":
    print("🔍 Diagnostic du problème des créneaux")
    print("=" * 50)
    
    # Vérifier que le serveur est accessible
    try:
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code != 200:
            print("❌ Serveur non accessible")
            exit(1)
    except:
        print("❌ Serveur non accessible")
        exit(1)
    
    print("✅ Serveur accessible")
    print()
    
    # Tests
    test_practitioners()
    test_services()
    test_practitioner_availabilities()
    test_slots_api()
    
    print("🏁 Diagnostic terminé")
