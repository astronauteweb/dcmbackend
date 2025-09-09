"""
Script de test pour les nouveaux endpoints de disponibilités
"""
import requests
import json
from datetime import datetime, date

# Configuration
BASE_URL = "http://localhost:8000"
PRACTITIONER_ID = 1  # Assurez-vous qu'un praticien avec cet ID existe

def test_weekly_availability():
    """Test de création de disponibilités hebdomadaires"""
    print("=== Test Disponibilités Hebdomadaires ===")
    
    url = f"{BASE_URL}/api/practitioners/availability/weekly"
    payload = {
        "practitioner_id": PRACTITIONER_ID,
        "days_of_week": ["monday", "tuesday", "wednesday", "thursday", "friday"],
        "time_slots": [
            {"start_time": "09:00", "end_time": "12:00"},
            {"start_time": "14:00", "end_time": "17:00"}
        ],
        "start_date": "2024-09-01",
        "end_date": "2024-11-30"
    }
    
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Succès: {result['message']}")
            print(f"📊 Créneaux créés: {result['created_count']}")
            print(f"📋 Premiers créneaux:")
            for avail in result['availabilities'][:3]:
                print(f"  - {avail['start_datetime']} → {avail['end_datetime']}")
        else:
            print(f"❌ Erreur: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print()

def test_monthly_availability():
    """Test de création de disponibilités mensuelles"""
    print("=== Test Disponibilités Mensuelles ===")
    
    url = f"{BASE_URL}/api/practitioners/availability/monthly"
    payload = {
        "practitioner_id": PRACTITIONER_ID,
        "days_of_month": [1, 15, 30],
        "time_slots": [
            {"start_time": "10:00", "end_time": "16:00"}
        ],
        "start_date": "2024-09-01",
        "end_date": "2024-12-31"
    }
    
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Succès: {result['message']}")
            print(f"📊 Créneaux créés: {result['created_count']}")
            print(f"📋 Premiers créneaux:")
            for avail in result['availabilities'][:3]:
                print(f"  - {avail['start_datetime']} → {avail['end_datetime']}")
        else:
            print(f"❌ Erreur: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print()

def test_get_practitioner_availabilities():
    """Test de récupération des disponibilités d'un praticien"""
    print("=== Test Récupération Disponibilités ===")
    
    url = f"{BASE_URL}/api/practitioners/{PRACTITIONER_ID}/availability/all"
    
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            availabilities = response.json()
            print(f"✅ Succès: {len(availabilities)} disponibilités trouvées")
            
            # Grouper par type de récurrence
            weekly_count = sum(1 for a in availabilities if a.get('is_recurring') and 'weekly' in (a.get('recurrence_pattern') or ''))
            monthly_count = sum(1 for a in availabilities if a.get('is_recurring') and 'monthly' in (a.get('recurrence_pattern') or ''))
            
            print(f"📊 Hebdomadaires: {weekly_count}")
            print(f"📊 Mensuelles: {monthly_count}")
            
        else:
            print(f"❌ Erreur: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print()

def test_validation_errors():
    """Test des erreurs de validation"""
    print("=== Test Erreurs de Validation ===")
    
    # Test avec des données invalides
    url = f"{BASE_URL}/api/practitioners/availability/weekly"
    invalid_payload = {
        "practitioner_id": PRACTITIONER_ID,
        "days_of_week": ["invalid_day"],  # Jour invalide
        "time_slots": [
            {"start_time": "25:00", "end_time": "12:00"}  # Heure invalide
        ],
        "start_date": "2024-09-01"
    }
    
    try:
        response = requests.post(url, json=invalid_payload)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 422:
            print("✅ Validation correctement rejetée")
            errors = response.json()
            print(f"📋 Erreurs: {json.dumps(errors, indent=2)}")
        else:
            print(f"❌ Validation non détectée: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print()

if __name__ == "__main__":
    print("🚀 Test des endpoints de disponibilités")
    print("=" * 50)
    
    # Vérifier que le serveur est accessible
    try:
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code != 200:
            print("❌ Serveur non accessible. Assurez-vous que le backend est démarré.")
            exit(1)
    except:
        print("❌ Serveur non accessible. Assurez-vous que le backend est démarré.")
        exit(1)
    
    print("✅ Serveur accessible")
    print()
    
    # Exécuter les tests
    test_weekly_availability()
    test_monthly_availability() 
    test_get_practitioner_availabilities()
    test_validation_errors()
    
    print("🏁 Tests terminés")
