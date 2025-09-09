#!/usr/bin/env python3
import requests
import json

def test_questionnaire_api():
    url = "http://127.0.0.1:8000/api/questionnaires/for-service/Spa%20b%C3%A9b%C3%A9"
    
    try:
        response = requests.get(url)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_questionnaire_api()
