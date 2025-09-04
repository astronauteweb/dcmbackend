#!/usr/bin/env python3
"""
Test direct de l'endpoint questionnaire
"""

import requests
import urllib.parse

def test_questionnaire_endpoint():
    base_url = "http://127.0.0.1:8000"
    
    # Test avec différents encodages
    test_cases = [
        "Spa bébé",
        "Spa%20bébé", 
        "Spa%20b%C3%A9b%C3%A9",
        urllib.parse.quote("Spa bébé"),
    ]
    
    for service_name in test_cases:
        print(f"\n=== Test avec: '{service_name}' ===")
        
        try:
            url = f"{base_url}/api/questionnaires/for-service/{service_name}"
            print(f"URL: {url}")
            
            response = requests.get(url)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Questionnaire requis: {data.get('questionnaire_required', False)}")
                if data.get('questionnaire_required'):
                    print(f"Titre: {data['questionnaire']['title']}")
            else:
                print(f"Erreur: {response.text}")
                
        except Exception as e:
            print(f"Exception: {e}")

    # Test direct du mapping
    print(f"\n=== Test mapping direct ===")
    from app.services.questionnaire_service import QuestionnaireService
    from app.core.database import SessionLocal
    
    db = SessionLocal()
    service = QuestionnaireService(db)
    
    test_names = ["Spa bébé", "Massage prénatal", "Bain enveloppé"]
    for name in test_names:
        result = service.get_questionnaire_for_service(name)
        print(f"'{name}': {'Trouvé' if result else 'Non trouvé'}")
        if result:
            print(f"  Type: {result['type']}")
    
    db.close()

if __name__ == "__main__":
    test_questionnaire_endpoint()
