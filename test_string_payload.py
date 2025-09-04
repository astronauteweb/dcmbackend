#!/usr/bin/env python3
import requests

def test_string_payload():
    url = "http://127.0.0.1:8000/api/questionnaires/submit"
    
    # Test avec strings (comme le frontend envoie)
    payload = {
        "booking_id": 20,
        "questionnaire_type": "spa_baby",
        "responses": {
            "q1": "false",
            "q2": "false", 
            "q3": "false",
            "q4": "false"
        }
    }
    
    print(f"Testing payload with strings: {payload}")
    
    try:
        response = requests.post(url, json=payload)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 422:
            error_data = response.json()
            print(f"422 Error Details: {error_data}")
        elif response.status_code == 200:
            print(f"Success: {response.json()}")
        else:
            print(f"Other error: {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_string_payload()
