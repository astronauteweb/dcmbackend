#!/usr/bin/env python3
import requests
from datetime import date

def test_daily_limits():
    base_url = "http://127.0.0.1:8000/api/daily-limits"
    
    # Test sans paramètre (devrait échouer)
    print("=== Test sans paramètre ===")
    try:
        response = requests.get(f"{base_url}/summary")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Exception: {e}")
    
    # Test avec paramètre (devrait fonctionner)
    print("\n=== Test avec paramètre ===")
    try:
        today = date.today().isoformat()
        response = requests.get(f"{base_url}/summary?target_date={today}")
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print(f"Response: {response.json()}")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_daily_limits()
