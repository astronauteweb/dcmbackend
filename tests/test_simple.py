"""
Tests simples sans dépendances externes problématiques
"""

def test_imports_basic():
    """Test que les imports de base fonctionnent"""
    from app.models import Service, Practitioner, Booking
    from app.core.database import SessionLocal
    assert Service is not None
    assert Practitioner is not None
    assert Booking is not None
    assert SessionLocal is not None


def test_database_connection():
    """Test que la connexion à la base de données fonctionne"""
    from app.core.database import SessionLocal
    from sqlalchemy import text
    
    db = SessionLocal()
    try:
        # Test simple de connexion
        result = db.execute(text("SELECT 1")).scalar()
        assert result == 1
    finally:
        db.close()


def test_models_creation():
    """Test que les modèles peuvent être instanciés"""
    from app.models import Service, ServiceCategory, Practitioner
    
    # Test création d'instances (sans sauvegarder)
    category = ServiceCategory(name="Test", slug="test")
    service = Service(name="Test Service", duration_minutes=60, requires_practitioners=1)
    practitioner = Practitioner(name="Test Practitioner")
    
    assert category.name == "Test"
    assert service.duration_minutes == 60
    assert practitioner.name == "Test Practitioner"
