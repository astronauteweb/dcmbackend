#!/usr/bin/env python3
"""
Test direct de l'API slots pour vérifier le nombre de créneaux
"""

import requests
import json

def test_api_slots():
    """Test de l'endpoint /api/slots"""
    
    url = "http://localhost:8000/api/slots"
    params = {
        "service_id": 1,
        "date": "2025-09-03"
    }
    
    try:
        response = requests.get(url, params=params)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            slots = response.json()
            print(f"Créneaux disponibles: {len(slots)}")
            
            for i, slot in enumerate(slots, 1):
                print(f"  {i}. {slot['start_time']} -> {slot['end_time']}")
            
            # Attendu : 6 créneaux
            if len(slots) == 6:
                print("✅ Correction réussie !")
            elif len(slots) == 2:
                print("❌ Problème persiste - seulement 2 créneaux")
            else:
                print(f"⚠️  Résultat inattendu: {len(slots)} créneaux")
        else:
            print(f"Erreur: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Serveur backend non accessible sur http://localhost:8000")
    except Exception as e:
        print(f"Erreur: {e}")

if __name__ == "__main__":
    test_api_slots()
