# Guide de test - API DouxCeMoman

## 🚀 Démarrer le serveur
```bash
cd I:\Dev\workspace windsurf\douxcemomanbackend
uvicorn app.main:app --reload
```

Serveur accessible sur : `http://localhost:8000`
Documentation interactive : `http://localhost:8000/docs`

## 📋 Tests avec curl/PowerShell

### 1. Récupérer les services disponibles
```bash
curl -X GET "http://localhost:8000/api/services"
```

### 2. Créer une disponibilité hebdomadaire (Lundi 9h-17h)
```bash
curl -X POST "http://localhost:8000/api/practitioners/1/availability/weekly" \
  -H "Content-Type: application/json" \
  -d '{
    "day_of_week": 0,
    "start_time": "09:00",
    "end_time": "17:00",
    "effective_from": "2025-08-25"
  }'
```

### 3. Créer une exception (congé le 2025-09-01)
```bash
curl -X POST "http://localhost:8000/api/practitioners/1/availability/exception" \
  -H "Content-Type: application/json" \
  -d '{
    "start_datetime": "2025-09-01T09:00:00",
    "end_datetime": "2025-09-01T17:00:00",
    "availability_type": "CLOSED",
    "reason": "Congé personnel"
  }'
```

### 4. Consulter les disponibilités pour une date
```bash
curl -X GET "http://localhost:8000/api/practitioners/1/availability?date=2025-09-02"
```

### 5. Récupérer les créneaux disponibles pour un service
```bash
curl -X GET "http://localhost:8000/api/slots?service_id=1&date=2025-09-02"
```

### 6. Créer une réservation
```bash
curl -X POST "http://localhost:8000/api/bookings" \
  -H "Content-Type: application/json" \
  -d '{
    "service_id": 1,
    "start_time": "2025-09-02T10:00:00",
    "customer_name": "Jean Dupont",
    "customer_email": "jean@example.com",
    "customer_phone": "0123456789",
    "notes": "Première visite"
  }'
```

## 🔧 Tests PowerShell (Windows)

### Créer une disponibilité
```powershell
$body = @{
    day_of_week = 0
    start_time = "09:00"
    end_time = "17:00"
    effective_from = "2025-08-25"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/practitioners/1/availability/weekly" -Method POST -Body $body -ContentType "application/json"
```

### Récupérer les services
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/services" -Method GET
```

### Récupérer toutes les réservations
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/bookings" -Method GET
```

### Récupérer les réservations avec filtres
```powershell
# Par statut
Invoke-RestMethod -Uri "http://localhost:8000/api/bookings?status=confirmed" -Method GET

# Par praticien
Invoke-RestMethod -Uri "http://localhost:8000/api/bookings?practitioner_id=1" -Method GET

# Par période
Invoke-RestMethod -Uri "http://localhost:8000/api/bookings?date_from=2025-09-01&date_to=2025-09-07" -Method GET
```

### Récupérer une réservation spécifique
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/bookings/1" -Method GET
```

### Récupérer la liste des praticiens
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/practitioners" -Method GET
```

## 🌐 Interface web FastAPI

Ouvre `http://localhost:8000/docs` dans ton navigateur pour :
- Voir tous les endpoints disponibles
- Tester directement depuis l'interface
- Voir les schémas de données
- Exécuter des requêtes interactives

## 📊 Scénario de test complet

1. **Créer les disponibilités des praticiens** (Lundi-Vendredi 9h-17h)
2. **Ajouter quelques exceptions** (congés, fermetures)
3. **Consulter les créneaux disponibles** pour différents services
4. **Créer des réservations** 
5. **Vérifier que les créneaux se bloquent** correctement

## 🛠️ Outils recommandés

- **FastAPI Docs** : `http://localhost:8000/docs` (le plus simple)
- **Postman** : Interface graphique pour tester les APIs
- **curl** : Ligne de commande (Linux/Mac/Windows)
- **PowerShell** : `Invoke-RestMethod` (Windows)
- **Thunder Client** : Extension VS Code
