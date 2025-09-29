"""
Configuration globale des tests pour Doux ce Moman Backend
Fixtures partagées et setup de base de données de test
"""
import os
import pytest
from typing import Generator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

# Configuration de test avant les imports de l'app
os.environ["TESTING"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-for-testing-only"

from app.main import app
from app.core.database import get_db, Base
from app.models import *  # Import tous les modèles pour créer les tables


# Base de données de test en mémoire
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session")
def db_engine():
    """Engine de base de données pour toute la session de test"""
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine) -> Generator[Session, None, None]:
    """Session de base de données isolée pour chaque test"""
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Client de test FastAPI avec DB de test"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client: TestClient, db_session: Session):
    """Headers d'authentification pour les tests d'API protégées"""
    from app.models import PractitionerUser
    from app.services.auth_service import AuthService
    
    # Créer un utilisateur de test
    auth_service = AuthService(db_session)
    user_data = {
        "email": "test@douxcemoman.fr",
        "password": "TestPassword123!",
        "name": "Test User",
        "role": "admin"
    }
    
    user = auth_service.create_user(**user_data)
    
    # Se connecter et récupérer le token
    login_response = client.post("/api/auth/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    
    return {"Authorization": f"Bearer {token}"}


# Marqueurs pytest personnalisés
def pytest_configure(config):
    """Configuration des marqueurs personnalisés"""
    config.addinivalue_line("markers", "unit: Tests unitaires")
    config.addinivalue_line("markers", "integration: Tests d'intégration")
    config.addinivalue_line("markers", "api: Tests d'endpoints API")
    config.addinivalue_line("markers", "auth: Tests d'authentification")
    config.addinivalue_line("markers", "booking: Tests de réservation")
    config.addinivalue_line("markers", "payment: Tests de paiement")
    config.addinivalue_line("markers", "slow: Tests lents")
    config.addinivalue_line("markers", "external: Tests avec services externes")


def pytest_collection_modifyitems(config, items):
    """Modification automatique des tests selon leur localisation"""
    for item in items:
        # Marquer automatiquement selon le chemin
        if "unit/" in str(item.fspath):
            item.add_marker(pytest.mark.unit)
        elif "integration/" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        
        # Marquer selon le nom du fichier
        if "test_auth" in str(item.fspath):
            item.add_marker(pytest.mark.auth)
        elif "test_booking" in str(item.fspath):
            item.add_marker(pytest.mark.booking)
        elif "test_payment" in str(item.fspath):
            item.add_marker(pytest.mark.payment)
