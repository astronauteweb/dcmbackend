"""
Tests pour les limites quotidiennes de réservations
"""

import pytest
from datetime import datetime, date, time
from sqlalchemy.orm import Session

from app.models import Booking, Service, Practitioner
from app.services.daily_limits_service import DailyLimitsService
from app.core.database import get_db


class TestDailyLimitsService:
    """Tests pour le service de limites quotidiennes"""
    
    @pytest.fixture
    def db_session(self):
        """Fixture pour la session de base de données"""
        db = next(get_db())
        yield db
        db.close()
    
    @pytest.fixture
    def daily_limits_service(self, db_session):
        """Fixture pour le service de limites quotidiennes"""
        return DailyLimitsService(db_session)
    
    @pytest.fixture
    def test_date(self):
        """Date de test"""
        return date(2024, 3, 15)  # Vendredi
    
    @pytest.fixture
    def spa_baby_service(self, db_session):
        """Service Spa bébé pour les tests"""
        service = db_session.query(Service).filter(Service.name == "Spa bébé").first()
        if not service:
            service = Service(
                name="Spa bébé",
                duration_minutes=45,
                price=65.0,
                is_active=True,
                room_type_required="wellness"
            )
            db_session.add(service)
            db_session.commit()
        return service
    
    @pytest.fixture
    def massage_service(self, db_session):
        """Service Massage prénatal pour les tests"""
        service = db_session.query(Service).filter(Service.name == "Massage prénatal").first()
        if not service:
            service = Service(
                name="Massage prénatal",
                duration_minutes=60,
                price=70.0,
                is_active=True,
                room_type_required="massage"
            )
            db_session.add(service)
            db_session.commit()
        return service
    
    @pytest.fixture
    def test_practitioners(self, db_session):
        """Praticiens de test"""
        practitioners = []
        for i in range(2):
            practitioner = Practitioner(
                name=f"Praticien Test {i+1}",
                email=f"test{i+1}@example.com",
                is_active=True
            )
            db_session.add(practitioner)
            practitioners.append(practitioner)
        
        db_session.commit()
        return practitioners
    
    def create_test_booking(self, db_session, service, practitioner, start_time, status="confirmed"):
        """Crée une réservation de test"""
        booking = Booking(
            service_id=service.id,
            practitioner_id=practitioner.id,
            client_name="Client Test",
            client_email="client@test.com",
            client_phone="0123456789",
            start_time=start_time,
            end_time=start_time.replace(
                hour=start_time.hour + service.duration_minutes // 60,
                minute=start_time.minute + service.duration_minutes % 60
            ),
            status=status
        )
        db_session.add(booking)
        db_session.commit()
        return booking
    
    def test_spa_baby_daily_count_empty(self, daily_limits_service, test_date):
        """Test comptage spa bébé sur journée vide"""
        count = daily_limits_service.get_spa_baby_daily_count(test_date)
        assert count == 0
    
    def test_spa_baby_daily_count_with_bookings(
        self, daily_limits_service, db_session, spa_baby_service, 
        test_practitioners, test_date
    ):
        """Test comptage spa bébé avec réservations"""
        # Créer 2 réservations spa bébé
        start_time1 = datetime.combine(test_date, time(9, 0))
        start_time2 = datetime.combine(test_date, time(14, 0))
        
        self.create_test_booking(db_session, spa_baby_service, test_practitioners[0], start_time1)
        self.create_test_booking(db_session, spa_baby_service, test_practitioners[0], start_time2)
        
        count = daily_limits_service.get_spa_baby_daily_count(test_date)
        assert count == 2
    
    def test_spa_baby_can_book_under_limit(
        self, daily_limits_service, db_session, spa_baby_service, 
        test_practitioners, test_date
    ):
        """Test possibilité de réserver spa bébé sous la limite"""
        # Créer 2 réservations (limite = 3)
        start_time1 = datetime.combine(test_date, time(9, 0))
        start_time2 = datetime.combine(test_date, time(14, 0))
        
        self.create_test_booking(db_session, spa_baby_service, test_practitioners[0], start_time1)
        self.create_test_booking(db_session, spa_baby_service, test_practitioners[0], start_time2)
        
        can_book = daily_limits_service.can_book_spa_baby(test_date)
        assert can_book is True
    
    def test_spa_baby_cannot_book_at_limit(
        self, daily_limits_service, db_session, spa_baby_service, 
        test_practitioners, test_date
    ):
        """Test impossibilité de réserver spa bébé à la limite"""
        # Créer 3 réservations (limite = 3)
        times = [time(9, 0), time(11, 0), time(14, 0)]
        
        for t in times:
            start_time = datetime.combine(test_date, t)
            self.create_test_booking(db_session, spa_baby_service, test_practitioners[0], start_time)
        
        can_book = daily_limits_service.can_book_spa_baby(test_date)
        assert can_book is False
    
    def test_massage_daily_count_empty(self, daily_limits_service, test_date):
        """Test comptage massages sur journée vide"""
        count = daily_limits_service.get_massage_daily_count(test_date)
        assert count == 0
    
    def test_massage_daily_count_with_bookings(
        self, daily_limits_service, db_session, massage_service, 
        test_practitioners, test_date
    ):
        """Test comptage massages avec réservations"""
        # Créer 3 réservations massage
        times = [time(9, 0), time(11, 0), time(14, 0)]
        
        for t in times:
            start_time = datetime.combine(test_date, t)
            self.create_test_booking(db_session, massage_service, test_practitioners[0], start_time)
        
        count = daily_limits_service.get_massage_daily_count(test_date)
        assert count == 3
    
    def test_massage_can_book_under_limit(
        self, daily_limits_service, db_session, massage_service, 
        test_practitioners, test_date
    ):
        """Test possibilité de réserver massage sous la limite"""
        # Créer 2 réservations (limite = 4)
        start_time1 = datetime.combine(test_date, time(9, 0))
        start_time2 = datetime.combine(test_date, time(14, 0))
        
        self.create_test_booking(db_session, massage_service, test_practitioners[0], start_time1)
        self.create_test_booking(db_session, massage_service, test_practitioners[1], start_time2)
        
        can_book = daily_limits_service.can_book_massage(test_date)
        assert can_book is True
    
    def test_massage_cannot_book_at_limit(
        self, daily_limits_service, db_session, massage_service, 
        test_practitioners, test_date
    ):
        """Test impossibilité de réserver massage à la limite"""
        # Créer 4 réservations (limite = 4)
        times = [time(9, 0), time(11, 0), time(14, 0), time(16, 0)]
        
        for i, t in enumerate(times):
            start_time = datetime.combine(test_date, t)
            practitioner = test_practitioners[i % 2]  # Alterner les praticiens
            self.create_test_booking(db_session, massage_service, practitioner, start_time)
        
        can_book = daily_limits_service.can_book_massage(test_date)
        assert can_book is False
    
    def test_massage_distribution_by_practitioner(
        self, daily_limits_service, db_session, massage_service, 
        test_practitioners, test_date
    ):
        """Test répartition des massages par praticien"""
        # Praticien 1: 2 massages, Praticien 2: 1 massage
        times_p1 = [time(9, 0), time(11, 0)]
        times_p2 = [time(14, 0)]
        
        for t in times_p1:
            start_time = datetime.combine(test_date, t)
            self.create_test_booking(db_session, massage_service, test_practitioners[0], start_time)
        
        for t in times_p2:
            start_time = datetime.combine(test_date, t)
            self.create_test_booking(db_session, massage_service, test_practitioners[1], start_time)
        
        distribution = daily_limits_service.get_massage_distribution_by_practitioner(test_date)
        
        assert distribution[test_practitioners[0].id] == 2
        assert distribution[test_practitioners[1].id] == 1
    
    def test_preferred_practitioner_for_massage(
        self, daily_limits_service, db_session, massage_service, 
        test_practitioners, test_date
    ):
        """Test sélection du praticien préféré pour massage"""
        # Praticien 1: 2 massages (limite individuelle atteinte)
        # Praticien 2: 1 massage (préféré)
        times_p1 = [time(9, 0), time(11, 0)]
        times_p2 = [time(14, 0)]
        
        for t in times_p1:
            start_time = datetime.combine(test_date, t)
            self.create_test_booking(db_session, massage_service, test_practitioners[0], start_time)
        
        for t in times_p2:
            start_time = datetime.combine(test_date, t)
            self.create_test_booking(db_session, massage_service, test_practitioners[1], start_time)
        
        preferred_id = daily_limits_service.get_preferred_practitioner_for_massage(test_date)
        assert preferred_id == test_practitioners[1].id
    
    def test_preferred_practitioner_none_when_limit_reached(
        self, daily_limits_service, db_session, massage_service, 
        test_practitioners, test_date
    ):
        """Test aucun praticien préféré quand limite globale atteinte"""
        # 4 massages au total (limite globale atteinte)
        times = [time(9, 0), time(11, 0), time(14, 0), time(16, 0)]
        
        for i, t in enumerate(times):
            start_time = datetime.combine(test_date, t)
            practitioner = test_practitioners[i % 2]
            self.create_test_booking(db_session, massage_service, practitioner, start_time)
        
        preferred_id = daily_limits_service.get_preferred_practitioner_for_massage(test_date)
        assert preferred_id is None
    
    def test_check_service_daily_limit_spa_baby(
        self, daily_limits_service, db_session, spa_baby_service, 
        test_practitioners, test_date
    ):
        """Test vérification limite quotidienne pour spa bébé"""
        # Créer 2 réservations spa bébé
        times = [time(9, 0), time(14, 0)]
        
        for t in times:
            start_time = datetime.combine(test_date, t)
            self.create_test_booking(db_session, spa_baby_service, test_practitioners[0], start_time)
        
        result = daily_limits_service.check_service_daily_limit("Spa bébé", test_date)
        
        assert result["service_type"] == "spa_baby"
        assert result["current_count"] == 2
        assert result["daily_limit"] == 3
        assert result["can_book"] is True
        assert result["remaining_slots"] == 1
    
    def test_check_service_daily_limit_massage(
        self, daily_limits_service, db_session, massage_service, 
        test_practitioners, test_date
    ):
        """Test vérification limite quotidienne pour massage"""
        # Créer 3 réservations massage
        times = [time(9, 0), time(11, 0), time(14, 0)]
        
        for i, t in enumerate(times):
            start_time = datetime.combine(test_date, t)
            practitioner = test_practitioners[i % 2]
            self.create_test_booking(db_session, massage_service, practitioner, start_time)
        
        result = daily_limits_service.check_service_daily_limit("Massage prénatal", test_date)
        
        assert result["service_type"] == "massage"
        assert result["current_count"] == 3
        assert result["daily_limit"] == 4
        assert result["can_book"] is True
        assert result["remaining_slots"] == 1
        assert "distribution_by_practitioner" in result
        assert "preferred_practitioner_id" in result
    
    def test_check_service_daily_limit_unlimited(self, daily_limits_service, test_date):
        """Test vérification limite pour service sans limite"""
        result = daily_limits_service.check_service_daily_limit("Service illimité", test_date)
        
        assert result["service_type"] == "unlimited"
        assert result["current_count"] == 0
        assert result["daily_limit"] is None
        assert result["can_book"] is True
        assert result["remaining_slots"] is None
    
    def test_daily_limits_summary(
        self, daily_limits_service, db_session, spa_baby_service, 
        massage_service, test_practitioners, test_date
    ):
        """Test résumé complet des limites quotidiennes"""
        # Créer quelques réservations
        spa_time = datetime.combine(test_date, time(9, 0))
        massage_time = datetime.combine(test_date, time(14, 0))
        
        self.create_test_booking(db_session, spa_baby_service, test_practitioners[0], spa_time)
        self.create_test_booking(db_session, massage_service, test_practitioners[1], massage_time)
        
        summary = daily_limits_service.get_daily_limits_summary(test_date)
        
        assert summary["date"] == test_date.isoformat()
        
        # Vérifier spa bébé
        spa_info = summary["spa_baby"]
        assert spa_info["current_count"] == 1
        assert spa_info["daily_limit"] == 3
        assert spa_info["can_book"] is True
        assert spa_info["remaining_slots"] == 2
        
        # Vérifier massage
        massage_info = summary["massage"]
        assert massage_info["current_count"] == 1
        assert massage_info["daily_limit"] == 4
        assert massage_info["can_book"] is True
        assert massage_info["remaining_slots"] == 3
        assert "distribution_by_practitioner" in massage_info
        assert "preferred_practitioner_id" in massage_info
