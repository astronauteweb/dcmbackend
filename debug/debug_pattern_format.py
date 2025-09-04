"""
Script pour analyser le format exact des recurrence_pattern
"""
import requests
import json

def analyze_pattern_format():
    """Analyse le format des patterns dans les disponibilités"""
    
    # Récupérer les disponibilités du praticien 1
    response = requests.get("http://localhost:8000/api/practitioners/1/availability/all")
    
    if response.status_code == 200:
        availabilities = response.json()
        print(f"✅ Trouvé {len(availabilities)} disponibilités")
        
        # Analyser les premiers patterns
        for i, avail in enumerate(availabilities[:3]):
            print(f"\n--- Disponibilité {i+1} ---")
            print(f"ID: {avail['id']}")
            print(f"Start: {avail['start_datetime']}")
            print(f"End: {avail['end_datetime']}")
            print(f"Is recurring: {avail['is_recurring']}")
            
            if avail.get('recurrence_pattern'):
                try:
                    pattern = json.loads(avail['recurrence_pattern'])
                    print(f"Pattern JSON:")
                    print(json.dumps(pattern, indent=2))
                except:
                    print(f"Pattern brut: {avail['recurrence_pattern']}")
            else:
                print("Pas de recurrence_pattern")
    else:
        print(f"❌ Erreur: {response.status_code}")

if __name__ == "__main__":
    analyze_pattern_format()
