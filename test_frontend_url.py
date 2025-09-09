#!/usr/bin/env python3
import requests
import json

def test_frontend_url():
    # URL exacte que le frontend utilise
    service_name = "Spa bébé"
    encoded_name = requests.utils.quote(service_name, safe='')
    url = f"http://127.0.0.1:8000/api/questionnaires/for-service/{encoded_name}"
    
    print(f"=== Test URL Frontend ===")
    print(f"Service name: {service_name}")
    print(f"Encoded name: {encoded_name}")
    print(f"URL: {url}")
    
    try:
        response = requests.get(url)
        print(f"\nStatus: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse structure:")
            print(f"- Type: {data.get('type')}")
            print(f"- Title: {data.get('title')}")
            print(f"- Description: {data.get('description')}")
            print(f"- Questions: {len(data.get('questions', []))}")
            
            print(f"\nFull response:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_frontend_url()
