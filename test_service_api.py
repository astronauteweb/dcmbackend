import sys
sys.path.append('.')
from app.models import Service
from app.core.database import SessionLocal
import requests
import json

# Test direct database access
print("=== Test Database ===")
db = SessionLocal()
service = db.query(Service).filter(Service.id == 3).first()
print(f'Service: {service.name}')
print(f'room_type_required type: {type(service.room_type_required)}')
print(f'room_type_required value: {service.room_type_required}')
if service.room_type_required:
    print(f'room_type_required.value: {service.room_type_required.value}')
db.close()

# Test API
print("\n=== Test API ===")
try:
    response = requests.get('http://localhost:8000/api/services?category_id=2')
    print(f'Status: {response.status_code}')
    if response.status_code == 200:
        data = response.json()
        print(f'Nombre de services: {len(data)}')
        if data:
            print('Premier service:')
            print(json.dumps(data[0], indent=2))
    else:
        print(f'Erreur: {response.text}')
except Exception as e:
    print(f'Erreur API: {e}')
