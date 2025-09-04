#!/usr/bin/env python3
import requests
import json

def debug_booking():
    url = "http://127.0.0.1:8000/api/bookings/21"
    
    try:
        response = requests.get(url)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("Full booking data:")
            print(json.dumps(data, indent=2, default=str))
            
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    debug_booking()
