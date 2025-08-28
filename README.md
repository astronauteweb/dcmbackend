# Douxce Backend – Gestion des Réservations

Ce document sert de guide et de spécification technique pour le projet backend de l'application DouxCeMoman.

---

## 1. Spécifications Techniques

- **Langage** : Python 3.11+
- **Framework** : FastAPI
- **Serveur ASGI** : Uvicorn
- **Base de Données** :
  - **ORM** : SQLAlchemy
  - **Moteur (Développement)** : SQLite (fichier local `reservations.db`)
  - **Moteur (Production)** : Compatible PostgreSQL, MySQL, etc. (configurable via `.env`)
- **Validation des Données** : Pydantic
- **Gestion des Dépendances** : `pip` et `requirements.txt`
- **Tests** : Pytest avec `httpx` pour les requêtes asynchrones.
- **Conteneurisation** : Docker (via `Dockerfile`)
- **Variables d'environnement** : `python-dotenv` (gestion via fichier `.env`)

---

## 2. Structure du Projet

Le projet suit une architecture modulaire pour séparer les responsabilités.

```
.DouxCeMomanBackEnd/
├── app/                  # Code source de l'application
│   ├── api/
│   │   └── reservations.py # Endpoints REST pour les réservations
│   ├── __init__.py
│   ├── crud.py           # Logique métier (Create, Read, Update, Delete)
│   ├── db.py             # Configuration et session de la base de données
│   ├── main.py           # Point d'entrée de l'application FastAPI
│   ├── models.py         # Modèles de table SQLAlchemy
│   └── schemas.py        # Schémas de données Pydantic (validation)
├── tests/                # Tests unitaires et d'intégration
│   └── test_reservations.py
├── .env                  # Fichier pour les variables d'environnement (NON versionné)
├── .gitignore            # Fichiers et dossiers ignorés par Git
├── Dockerfile            # Instructions pour construire l'image Docker
├── README.md             # Ce document
└── requirements.txt      # Dépendances Python
```

---

## 3. Instructions d'Utilisation

### Prérequis

- Python 3.11+
- pip

### Installation

1. Clonez le dépôt.
2. Installez les dépendances :
   ```bash
   pip install -r requirements.txt
   ```

### Lancement du Serveur

Pour démarrer le serveur en mode développement (avec rechargement automatique) :
```bash
uvicorn app.main:app --reload
```

- L'API sera accessible à l'adresse `http://localhost:8000`.
- La documentation interactive (Swagger UI) est disponible sur `http://localhost:8000/docs`.

### Lancer les Tests

Pour exécuter la suite de tests :
```bash
pytest
```

---

Pour toute question, contactez l’équipe technique.
