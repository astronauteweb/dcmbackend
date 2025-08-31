#!/usr/bin/env python3
"""
Script de test pour vérifier la création de booking avec un créneau valide
"""
import requests
import json
from datetime import datetime, timedelta

# Configuration
API_BASE_URL = "http://localhost:8000"

def test_booking_with_valid_slot():
    """Test avec un créneau qui devrait être couvert par les disponibilités"""
    
    # Test avec 10h-11h (devrait être dans 09h-12h)
    tomorrow = datetime.now() + timedelta(days=1)
    booking_time = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
    
    payload = {
        "service_id": 1,
        "start_time": booking_time.isoformat(),
        "customer_name": "Test Client",
        "customer_email": "test@example.com",
        "customer_phone": "0123456789",
        "notes": "Test avec créneau valide 10h-11h"
    }
    
    print("=== TEST BOOKING AVEC CRÉNEAU VALIDE ===")
    print(f"Créneau testé: {booking_time.strftime('%Y-%m-%d %H:%M')}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(f"{API_BASE_URL}/api/bookings", json=payload)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ SUCCÈS - Booking créé!")
            booking_data = response.json()
            print(f"ID booking: {booking_data['id']}")
            print(f"Praticiens assignés: {[p['name'] for p in booking_data['practitioners']]}")
        else:
            print("❌ ÉCHEC")
            
    except Exception as e:
        print(f"Erreur: {e}")

def test_booking_with_invalid_slot():
    """Test avec un créneau qui ne devrait PAS être couvert"""
    
    # Test avec 13h-14h (entre 09h-12h et 14h-17h)
    tomorrow = datetime.now() + timedelta(days=1)
    booking_time = tomorrow.replace(hour=13, minute=0, second=0, microsecond=0)
    
    payload = {
        "service_id": 1,
        "start_time": booking_time.isoformat(),
        "customer_name": "Test Client Invalid",
        "customer_email": "test@example.com",
        "customer_phone": "0123456789",
        "notes": "Test avec créneau invalide 13h-14h"
    }
    
    print("\n=== TEST BOOKING AVEC CRÉNEAU INVALIDE ===")
    print(f"Créneau testé: {booking_time.strftime('%Y-%m-%d %H:%M')}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(f"{API_BASE_URL}/api/bookings", json=payload)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 409:
            print("✅ CORRECT - Créneau rejeté comme attendu")
        else:
            print("❌ INATTENDU - Le créneau aurait dû être rejeté")
            
    except Exception as e:
        print(f"Erreur: {e}")

if __name__ == "__main__":
    test_booking_with_valid_slot()
    test_booking_with_invalid_slot()
