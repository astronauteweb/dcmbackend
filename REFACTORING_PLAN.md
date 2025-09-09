# Plan de Refactorisation Backend

## 🎯 Objectifs
- Nettoyer la structure du projet
- Éliminer les doublons
- Organiser les fichiers de debug/test
- Améliorer la maintenabilité

## 📁 Nouvelle Structure Proposée

```
douxcemomanbackend/
├── app/
│   ├── core/                    # Configuration centrale
│   │   ├── database.py         # Connexion DB unifiée
│   │   └── config.py           # Configuration app
│   ├── routers/                # Endpoints API
│   ├── services/               # Logique métier
│   ├── utils/                  # Utilitaires
│   ├── models.py
│   └── schemas.py
├── scripts/                    # Scripts utilitaires
│   ├── setup/                  # Scripts d'initialisation
│   │   ├── create_practitioner.py
│   │   ├── create_real_prestations.py
│   │   └── seed_data.py
│   └── maintenance/            # Scripts de maintenance
│       └── set_buffers_to_zero.py
├── debug/                      # Scripts de debug (dev only)
│   ├── availability/
│   ├── booking/
│   └── slots/
├── tests/                      # Tests organisés
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── alembic/                    # Migrations
└── docs/                       # Documentation
    └── api_examples.md
```

## 🗑️ Fichiers à Supprimer

### Doublons
- `app/db.py` (garder `database.py`)

### Fichiers Debug Redondants
- `debug_availability_check.py`
- `debug_availability_data.py`
- `debug_availability_pattern.py`
- `debug_booking_issue.py`
- `debug_booking_request.py`
- `debug_exact_request.py`
- `debug_pattern_format.py`
- `debug_practitioner_assignment.py`
- `debug_practitioner_availability.py`
- `debug_slot_generation.py`
- `debug_slots_detailed.py`
- `debug_slots_issue.py`
- `debug_500_error.py`
- `debug_api_assignment.py`

### Bases de Données de Test
- `test_availability.db`
- `test_booking_conflict.db`
- `test_practitioner_assignment.db`
- `test_simple.db`
- `test_slot_bug.db`

### Tests Redondants
- `test_availability_simple.py`
- `test_booking_conflict.py`
- `test_booking_creation.py`
- `test_booking_with_valid_slot.py`
- `test_conflict_fix.py`
- `test_delete_booking.py`
- `test_fix_verification.py`
- `test_overlap_blocking.py`
- `test_practitioner_assignment.py`
- `test_quick_slots.py`
- `test_real_booking.py`
- `test_simple.py`
- `test_slot_bug.py`

## 📦 Fichiers à Réorganiser

### Scripts Setup
- `create_practitioner.py` → `scripts/setup/`
- `create_real_prestations.py` → `scripts/setup/`
- `create_test_data.py` → `scripts/setup/`
- `seed_data.py` → `scripts/setup/`

### Scripts Maintenance
- `set_buffers_to_zero.py` → `scripts/maintenance/`
- `fix_availability_data.py` → `scripts/maintenance/`

### Documentation
- `test_api_examples.md` → `docs/api_examples.md`

### Tests Utiles (à garder)
- `test_api_slots.py` → `tests/integration/`
- `test_availability_endpoints.py` → `tests/integration/`

## 🔧 Améliorations Code

### 1. Unifier la Configuration DB
```python
# app/core/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from .config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### 2. Configuration Centralisée
```python
# app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "sqlite:///./reservations.db"
    debug: bool = False
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### 3. Améliorer requirements.txt
```txt
# Production
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
pydantic[email]==2.5.0
python-dotenv==1.0.0
alembic==1.12.1

# Development
pytest==7.4.3
httpx==0.25.2
```

## 📊 Impact Estimé

### Avant Refactoring
- **68 fichiers** à la racine
- **42 fichiers debug/test** non organisés
- **2 doublons** de configuration DB

### Après Refactoring
- **~15 fichiers** à la racine
- **Organisation claire** par dossiers
- **Configuration unifiée**
- **30+ fichiers supprimés**

## ⚡ Bénéfices

1. **Navigation simplifiée**
2. **Maintenance facilitée**
3. **Onboarding développeurs amélioré**
4. **Séparation claire dev/prod**
5. **Réduction de la dette technique**

## 🚀 Étapes d'Implémentation

1. Créer la nouvelle structure de dossiers
2. Déplacer les fichiers utiles
3. Supprimer les fichiers redondants
4. Unifier la configuration DB
5. Mettre à jour les imports
6. Tester l'application
7. Mettre à jour la documentation
