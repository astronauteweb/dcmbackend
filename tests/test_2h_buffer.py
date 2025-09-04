"""
Tests pour la logique de buffer 2h pour début d'activité - Approche TDD
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.models import Base, Service, ServiceCategory, RoomType
from app.services.buffer_service import BufferService


@pytest.fixture
def db_session():
    """Fixture pour une session de base de données de test"""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def setup_services(db_session: Session):
    """Setup des services avec différentes durées"""
    # Catégorie bébé
    baby_category = ServiceCategory(
        name="Pour Bébé",
        slug="bebe",
        is_active=True
    )
    
    # Catégorie maman
    mom_category = ServiceCategory(
        name="Pour Maman",
        slug="maman",
        is_active=True
    )
    
    db_session.add_all([baby_category, mom_category])
    db_session.flush()
    
    # Services avec différentes durées
    spa_baby = Service(
        category_id=baby_category.id,
        name="Spa Bébé",
        duration_minutes=45,
        requires_practitioners=1,
        room_type_required=RoomType.SPA_BATH_ROOM,
        is_active=True
    )
    
    wrapped_bath = Service(
        category_id=baby_category.id,
        name="Bain Enveloppé",
        duration_minutes=30,
        requires_practitioners=1,
        room_type_required=RoomType.SPA_BATH_ROOM,
        is_active=True
    )
    
    prenatal_massage = Service(
        category_id=mom_category.id,
        name="Massage Prénatal",
        duration_minutes=60,
        requires_practitioners=1,
        room_type_required=RoomType.MASSAGE_ROOM,
        is_active=True
    )
    
    postnatal_massage = Service(
        category_id=mom_category.id,
        name="Massage Postnatal",
        duration_minutes=90,
        requires_practitioners=1,
        room_type_required=RoomType.MASSAGE_ROOM,
        is_active=True
    )
    
    db_session.add_all([spa_baby, wrapped_bath, prenatal_massage, postnatal_massage])
    db_session.commit()
    
    return {
        "spa_baby": spa_baby,
        "wrapped_bath": wrapped_bath,
        "prenatal_massage": prenatal_massage,
        "postnatal_massage": postnatal_massage
    }


class TestTwoHourBuffer:
    """Tests pour la logique de buffer 2h pour début d'activité"""
    
    def test_calculate_buffer_for_45min_service(self, db_session, setup_services):
        """Test: Service de 45min doit avoir un buffer de 75min pour atteindre 2h"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Spa bébé = 45min, buffer nécessaire = 120 - 45 = 75min
        buffer_needed = buffer_service.calculate_startup_buffer(services["spa_baby"])
        
        assert buffer_needed == 75, f"Buffer pour service 45min devrait être 75min, obtenu {buffer_needed}"
    
    def test_calculate_buffer_for_30min_service(self, db_session, setup_services):
        """Test: Service de 30min doit avoir un buffer de 90min pour atteindre 2h"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Bain enveloppé = 30min, buffer nécessaire = 120 - 30 = 90min
        buffer_needed = buffer_service.calculate_startup_buffer(services["wrapped_bath"])
        
        assert buffer_needed == 90, f"Buffer pour service 30min devrait être 90min, obtenu {buffer_needed}"
    
    def test_calculate_buffer_for_60min_service(self, db_session, setup_services):
        """Test: Service de 60min doit avoir un buffer de 60min pour atteindre 2h"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Massage prénatal = 60min, buffer nécessaire = 120 - 60 = 60min
        buffer_needed = buffer_service.calculate_startup_buffer(services["prenatal_massage"])
        
        assert buffer_needed == 60, f"Buffer pour service 60min devrait être 60min, obtenu {buffer_needed}"
    
    def test_calculate_buffer_for_90min_service(self, db_session, setup_services):
        """Test: Service de 90min doit avoir un buffer de 30min pour atteindre 2h"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Massage postnatal = 90min, buffer nécessaire = 120 - 90 = 30min
        buffer_needed = buffer_service.calculate_startup_buffer(services["postnatal_massage"])
        
        assert buffer_needed == 30, f"Buffer pour service 90min devrait être 30min, obtenu {buffer_needed}"
    
    def test_calculate_buffer_for_service_longer_than_2h(self, db_session, setup_services):
        """Test: Service > 2h ne devrait pas avoir de buffer supplémentaire"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Créer un service de 150min (2h30)
        long_service = Service(
            category_id=services["prenatal_massage"].category_id,
            name="Massage Long",
            duration_minutes=150,
            requires_practitioners=1,
            room_type_required=RoomType.MASSAGE_ROOM,
            is_active=True
        )
        db_session.add(long_service)
        db_session.commit()
        
        # Service > 2h, buffer = 0
        buffer_needed = buffer_service.calculate_startup_buffer(long_service)
        
        assert buffer_needed == 0, f"Buffer pour service >2h devrait être 0, obtenu {buffer_needed}"
    
    def test_get_effective_duration_with_startup_buffer(self, db_session, setup_services):
        """Test: Durée effective = durée service + buffer startup"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Spa bébé: 45min + 75min buffer = 120min total
        effective_duration = buffer_service.get_effective_duration_with_startup_buffer(services["spa_baby"])
        
        assert effective_duration == 120, f"Durée effective devrait être 120min, obtenu {effective_duration}"
    
    def test_calculate_end_time_with_startup_buffer(self, db_session, setup_services):
        """Test: Calcul de l'heure de fin avec buffer startup"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        start_time = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        
        # Spa bébé: commence à 10h, finit à 12h (10h + 2h buffer)
        end_time = buffer_service.calculate_end_time_with_startup_buffer(
            services["spa_baby"], start_time
        )
        
        expected_end = start_time + timedelta(hours=2)
        assert end_time == expected_end, f"Heure de fin devrait être {expected_end}, obtenu {end_time}"
    
    def test_is_startup_period_active(self, db_session):
        """Test: Vérification si la période de démarrage est active"""
        buffer_service = BufferService(db_session)
        
        # Par défaut, la période de démarrage devrait être active
        is_active = buffer_service.is_startup_period_active()
        
        assert is_active == True, "La période de démarrage devrait être active par défaut"
    
    def test_disable_startup_period(self, db_session):
        """Test: Désactivation de la période de démarrage"""
        buffer_service = BufferService(db_session)
        
        # Désactiver la période de démarrage
        buffer_service.set_startup_period_active(False)
        
        is_active = buffer_service.is_startup_period_active()
        assert is_active == False, "La période de démarrage devrait être désactivée"
    
    def test_buffer_calculation_when_startup_disabled(self, db_session, setup_services):
        """Test: Pas de buffer quand la période de démarrage est désactivée"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Désactiver la période de démarrage
        buffer_service.set_startup_period_active(False)
        
        # Le buffer devrait être 0 quand la période est désactivée
        buffer_needed = buffer_service.calculate_startup_buffer(services["spa_baby"])
        
        assert buffer_needed == 0, f"Buffer devrait être 0 quand période désactivée, obtenu {buffer_needed}"
    
    def test_effective_duration_when_startup_disabled(self, db_session, setup_services):
        """Test: Durée effective = durée service quand startup désactivé"""
        services = setup_services
        buffer_service = BufferService(db_session)
        
        # Désactiver la période de démarrage
        buffer_service.set_startup_period_active(False)
        
        # La durée effective devrait être juste la durée du service
        effective_duration = buffer_service.get_effective_duration_with_startup_buffer(services["spa_baby"])
        
        assert effective_duration == 45, f"Durée effective devrait être 45min, obtenu {effective_duration}"
