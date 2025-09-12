import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base, get_db
from app.main import app
from app.models import Practitioner, PractitionerUser, AuthSession, AuditLog
from app.services.auth_service import AuthService
import bcrypt
from datetime import datetime, timedelta


# Configuration de la base de données de test
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_auth.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module")
def setup_database():
    """Créer les tables de test"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client(setup_database):
    """Client de test FastAPI"""
    return TestClient(app)

@pytest.fixture
def db_session(setup_database):
    """Session de base de données pour les tests"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def test_practitioner(db_session):
    """Créer un praticien de test"""
    practitioner = Practitioner(
        name="Dr. Test",
        email="test@example.com",
        is_active=True
    )
    db_session.add(practitioner)
    db_session.commit()
    db_session.refresh(practitioner)
    return practitioner

@pytest.fixture
def test_user(db_session, test_practitioner):
    """Créer un utilisateur praticien de test"""
    password_hash = bcrypt.hashpw("testpassword123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user = PractitionerUser(
        practitioner_id=test_practitioner.id,
        email="test@example.com",
        password_hash=password_hash,
        is_active=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


class TestAuthentication:
    """Tests TDD pour l'authentification"""

    def test_login_success(self, client, test_user):
        """Test: Connexion réussie avec credentials valides"""
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert data["user"]["email"] == "test@example.com"

    def test_login_invalid_credentials(self, client, test_user):
        """Test: Échec avec mauvais identifiants"""
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "wrongpassword"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        assert "Invalid credentials" in data["detail"]

    def test_login_nonexistent_user(self, client):
        """Test: Échec avec utilisateur inexistant"""
        response = client.post("/api/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "password123"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "Invalid credentials" in data["detail"]

    def test_login_inactive_user(self, client, db_session, test_user):
        """Test: Échec avec utilisateur inactif"""
        # Désactiver l'utilisateur
        test_user.is_active = False
        db_session.commit()
        
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "Account is inactive" in data["detail"]

    def test_login_rate_limiting(self, client, test_user):
        """Test: Protection contre brute force"""
        # Simuler 5 tentatives échouées
        for _ in range(5):
            client.post("/api/auth/login", json={
                "email": "test@example.com",
                "password": "wrongpassword"
            })
        
        # La 6ème tentative devrait être bloquée
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"  # Même avec le bon mot de passe
        })
        
        assert response.status_code == 429
        data = response.json()
        assert "Too many failed attempts" in data["detail"]

    def test_token_verification_valid(self, client, test_user):
        """Test: Validation des JWT tokens"""
        # D'abord se connecter pour obtenir un token
        login_response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        token = login_response.json()["access_token"]
        
        # Vérifier le token
        response = client.get("/api/auth/verify", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["user_id"] == test_user.id

    def test_token_verification_invalid(self, client):
        """Test: Rejet des tokens invalides"""
        response = client.get("/api/auth/verify", headers={
            "Authorization": "Bearer invalid_token"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "Invalid token" in data["detail"]

    def test_token_expiration(self, client, test_user):
        """Test: Gestion expiration tokens"""
        # Créer un token expiré (simulation)
        auth_service = AuthService()
        expired_token = auth_service.create_access_token(
            data={"sub": str(test_user.id)},
            expires_delta=timedelta(seconds=-1)  # Déjà expiré
        )
        
        response = client.get("/api/auth/verify", headers={
            "Authorization": f"Bearer {expired_token}"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "Token expired" in data["detail"]

    def test_logout(self, client, test_user):
        """Test: Déconnexion et invalidation token"""
        # Se connecter
        login_response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        token = login_response.json()["access_token"]
        
        # Se déconnecter
        response = client.post("/api/auth/logout", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        
        # Vérifier que le token est invalidé
        verify_response = client.get("/api/auth/verify", headers={
            "Authorization": f"Bearer {token}"
        })
        assert verify_response.status_code == 401

    def test_refresh_token(self, client, test_user):
        """Test: Renouvellement de token"""
        # Se connecter
        login_response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        refresh_token = login_response.json()["refresh_token"]
        
        # Renouveler le token
        response = client.post("/api/auth/refresh", json={
            "refresh_token": refresh_token
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_refresh_token_invalid(self, client):
        """Test: Rejet refresh token invalide"""
        response = client.post("/api/auth/refresh", json={
            "refresh_token": "invalid_refresh_token"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "Invalid refresh token" in data["detail"]


class TestRouteProtection:
    """Tests TDD pour la protection des routes"""

    def test_protected_route_without_token(self, client):
        """Test: Accès refusé sans token"""
        response = client.get("/api/backoffice/bookings")
        
        assert response.status_code == 401
        data = response.json()
        assert "Not authenticated" in data["detail"]

    def test_protected_route_with_invalid_token(self, client):
        """Test: Accès refusé token invalide"""
        response = client.get("/api/backoffice/bookings", headers={
            "Authorization": "Bearer invalid_token"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "Invalid token" in data["detail"]

    def test_protected_route_with_valid_token(self, client, test_user):
        """Test: Accès autorisé token valide"""
        # Se connecter pour obtenir un token
        login_response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        token = login_response.json()["access_token"]
        
        # Accéder à une route protégée
        response = client.get("/api/backoffice/bookings", headers={
            "Authorization": f"Bearer {token}"
        })
        
        # Le statut dépend de l'implémentation, mais ne devrait pas être 401
        assert response.status_code != 401

    def test_practitioner_access_own_bookings(self, client, test_user, db_session):
        """Test: Accès aux propres réservations"""
        # Se connecter
        login_response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        token = login_response.json()["access_token"]
        
        # Accéder aux réservations
        response = client.get("/api/backoffice/bookings", headers={
            "Authorization": f"Bearer {token}"
        })
        
        # Vérifier que seules les réservations du praticien sont retournées
        assert response.status_code == 200
        # Les tests spécifiques dépendront de l'implémentation

    def test_practitioner_cannot_access_others(self, client, test_user):
        """Test: Isolation des données"""
        # Se connecter
        login_response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })
        token = login_response.json()["access_token"]
        
        # Tenter d'accéder aux données d'un autre praticien
        response = client.get("/api/backoffice/bookings?practitioner_id=999", headers={
            "Authorization": f"Bearer {token}"
        })
        
        # Devrait soit ignorer le paramètre, soit retourner une erreur
        assert response.status_code in [200, 403]
        if response.status_code == 200:
            # Si 200, vérifier que les données sont filtrées
            data = response.json()
            # Tous les bookings retournés doivent appartenir au praticien connecté
            for booking in data:
                assert test_user.practitioner_id in [p["id"] for p in booking.get("practitioners", [])]


if __name__ == "__main__":
    pytest.main([__file__])
