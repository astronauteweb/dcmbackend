#!/usr/bin/env python3
import requests
import json

def test_questionnaire_submit():
    url = "http://127.0.0.1:8000/api/questionnaires/submit"
    
    # Payload exact du frontend
    payload = {
        "booking_id": 17,
        "questionnaire_type": "spa_baby",
        "responses": {
            "q1": False,
            "q2": False,
            "q3": False,
            "q4": False
        }
    }
    
    print(f"=== Test Questionnaire Submit ===")
    print(f"URL: {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(url, json=payload)
        print(f"\nStatus: {response.status_code}")
        
        if response.status_code == 422:
            error_data = response.json()
            print(f"Validation Error Details:")
            print(json.dumps(error_data, indent=2))
        elif response.status_code == 200:
            print(f"Success: {response.json()}")
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_questionnaire_submit()
