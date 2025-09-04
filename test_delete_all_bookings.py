#!/usr/bin/env python3
"""
Script de test pour l'endpoint DELETE /api/bookings
"""
import requests

def test_delete_all_bookings():
    url = "http://127.0.0.1:8000/api/bookings"
    
    try:
        # Vérifier d'abord combien de réservations existent
        response_get = requests.get(url)
        if response_get.status_code == 200:
            bookings = response_get.json()
            print(f"Nombre de réservations avant suppression: {len(bookings)}")
        
        # Supprimer toutes les réservations
        response = requests.delete(url)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Message: {data.get('message')}")
            print(f"Nombre supprimé: {data.get('deleted_count')}")
        else:
            print(f"Erreur: {response.text}")
            
        # Vérifier que toutes les réservations ont été supprimées
        response_check = requests.get(url)
        if response_check.status_code == 200:
            remaining_bookings = response_check.json()
            print(f"Nombre de réservations après suppression: {len(remaining_bookings)}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_delete_all_bookings()
