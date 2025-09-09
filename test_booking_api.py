#!/usr/bin/env python3
import requests

def test_booking_api():
    url = "http://127.0.0.1:8000/api/bookings/21"
    
    try:
        response = requests.get(url)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {data}")
            
            # Vérifier les champs de date
            print(f"\nstart_datetime: {data.get('start_datetime')}")
            print(f"end_datetime: {data.get('end_datetime')}")
            print(f"customer_name: {data.get('customer_name')}")
            print(f"customer_email: {data.get('customer_email')}")
            
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_booking_api()
