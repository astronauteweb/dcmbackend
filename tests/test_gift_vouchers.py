"""
Tests pour le système de bons cadeaux
"""

import pytest
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session

from app.models import GiftVoucher, GiftVoucherStatus, Booking, Service, Practitioner
from app.services.gift_voucher_service import GiftVoucherService
from app.core.database import get_db


class TestGiftVoucherService:
    """Tests pour le service de bons cadeaux"""
    
    @pytest.fixture
    def db_session(self):
        """Fixture pour la session de base de données"""
        db = next(get_db())
        yield db
        db.close()
    
    @pytest.fixture
    def gift_voucher_service(self, db_session):
        """Fixture pour le service de bons cadeaux"""
        return GiftVoucherService(db_session)
    
    @pytest.fixture
    def test_service(self, db_session):
        """Service de test pour les réservations"""
        service = Service(
            name="Test Service",
            duration_minutes=60,
            price=7000,  # 70€ en centimes
            is_active=True
        )
        db_session.add(service)
        db_session.commit()
        return service
    
    @pytest.fixture
    def test_practitioner(self, db_session):
        """Praticien de test"""
        practitioner = Practitioner(
            name="Test Practitioner",
            email="test@example.com",
            is_active=True
        )
        db_session.add(practitioner)
        db_session.commit()
        return practitioner
    
    def test_generate_voucher_number_format(self, gift_voucher_service):
        """Test format du numéro de bon généré"""
        voucher_number = gift_voucher_service.generate_voucher_number()
        
        # Vérifier le format XXXX-XXXX-XXXX
        assert len(voucher_number) == 14  # 12 caractères + 2 tirets
        assert voucher_number.count('-') == 2
        
        parts = voucher_number.split('-')
        assert len(parts) == 3
        assert all(len(part) == 4 for part in parts)
        
        # Vérifier que tous les caractères sont alphanumériques majuscules
        clean_number = voucher_number.replace('-', '')
        assert clean_number.isupper()
        assert clean_number.isalnum()
    
    def test_generate_voucher_number_uniqueness(self, gift_voucher_service):
        """Test unicité des numéros de bons générés"""
        numbers = set()
        for _ in range(100):  # Générer 100 numéros
            number = gift_voucher_service.generate_voucher_number()
            assert number not in numbers, "Numéro dupliqué généré"
            numbers.add(number)
    
    def test_create_gift_voucher_basic(self, gift_voucher_service):
        """Test création basique d'un bon cadeau"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,  # 50€
            purchaser_name="Jean Dupont",
            purchaser_email="jean@example.com"
        )
        
        assert voucher.id is not None
        assert voucher.amount_cents == 5000
        assert voucher.purchaser_name == "Jean Dupont"
        assert voucher.purchaser_email == "jean@example.com"
        assert voucher.status == GiftVoucherStatus.VALID
        assert voucher.payment_status == "pending"
        assert len(voucher.voucher_number) == 14
        
        # Vérifier la date d'expiration (12 mois par défaut)
        expected_expiry = date.today() + timedelta(days=12 * 30)
        assert voucher.expires_at == expected_expiry
    
    def test_create_gift_voucher_with_recipient(self, gift_voucher_service):
        """Test création d'un bon cadeau avec bénéficiaire"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=7500,  # 75€
            purchaser_name="Marie Martin",
            purchaser_email="marie@example.com",
            purchaser_phone="0123456789",
            recipient_name="Sophie Durand",
            recipient_email="sophie@example.com",
            personal_message="Joyeux anniversaire !",
            validity_months=6
        )
        
        assert voucher.purchaser_name == "Marie Martin"
        assert voucher.purchaser_phone == "0123456789"
        assert voucher.recipient_name == "Sophie Durand"
        assert voucher.recipient_email == "sophie@example.com"
        assert voucher.personal_message == "Joyeux anniversaire !"
        
        # Vérifier la validité personnalisée (6 mois)
        expected_expiry = date.today() + timedelta(days=6 * 30)
        assert voucher.expires_at == expected_expiry
    
    def test_get_voucher_by_number_found(self, gift_voucher_service):
        """Test récupération d'un bon par numéro - trouvé"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        
        found_voucher = gift_voucher_service.get_voucher_by_number(voucher.voucher_number)
        assert found_voucher is not None
        assert found_voucher.id == voucher.id
        assert found_voucher.voucher_number == voucher.voucher_number
    
    def test_get_voucher_by_number_not_found(self, gift_voucher_service):
        """Test récupération d'un bon par numéro - non trouvé"""
        found_voucher = gift_voucher_service.get_voucher_by_number("XXXX-XXXX-XXXX")
        assert found_voucher is None
    
    def test_get_voucher_by_number_case_insensitive(self, gift_voucher_service):
        """Test récupération d'un bon par numéro - insensible à la casse"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        
        # Tester avec des minuscules
        found_voucher = gift_voucher_service.get_voucher_by_number(voucher.voucher_number.lower())
        assert found_voucher is not None
        assert found_voucher.id == voucher.id
    
    def test_validate_voucher_valid(self, gift_voucher_service):
        """Test validation d'un bon cadeau valide"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        
        # Marquer comme payé
        voucher.payment_status = "paid"
        gift_voucher_service.db.commit()
        
        validation = gift_voucher_service.validate_voucher(voucher.voucher_number)
        
        assert validation["valid"] is True
        assert validation["voucher"].id == voucher.id
        assert validation["amount_cents"] == 5000
        assert "expires_at" in validation
    
    def test_validate_voucher_not_found(self, gift_voucher_service):
        """Test validation d'un bon cadeau inexistant"""
        validation = gift_voucher_service.validate_voucher("XXXX-XXXX-XXXX")
        
        assert validation["valid"] is False
        assert validation["error"] == "Bon cadeau non trouvé"
        assert validation["voucher"] is None
    
    def test_validate_voucher_already_used(self, gift_voucher_service):
        """Test validation d'un bon cadeau déjà utilisé"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        
        # Marquer comme utilisé
        voucher.status = GiftVoucherStatus.USED
        voucher.used_at = datetime.now()
        gift_voucher_service.db.commit()
        
        validation = gift_voucher_service.validate_voucher(voucher.voucher_number)
        
        assert validation["valid"] is False
        assert validation["error"] == "Bon cadeau déjà utilisé"
        assert "used_at" in validation
    
    def test_validate_voucher_expired(self, gift_voucher_service):
        """Test validation d'un bon cadeau expiré"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        
        # Définir une date d'expiration passée
        voucher.expires_at = date.today() - timedelta(days=1)
        voucher.payment_status = "paid"
        gift_voucher_service.db.commit()
        
        validation = gift_voucher_service.validate_voucher(voucher.voucher_number)
        
        assert validation["valid"] is False
        assert validation["error"] == "Bon cadeau expiré"
        
        # Vérifier que le statut a été mis à jour automatiquement
        gift_voucher_service.db.refresh(voucher)
        assert voucher.status == GiftVoucherStatus.EXPIRED
    
    def test_validate_voucher_not_paid(self, gift_voucher_service):
        """Test validation d'un bon cadeau non payé"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        
        # Le statut de paiement reste "pending" par défaut
        validation = gift_voucher_service.validate_voucher(voucher.voucher_number)
        
        assert validation["valid"] is False
        assert validation["error"] == "Bon cadeau non payé"
        assert validation["payment_status"] == "pending"
    
    def test_use_voucher_success(self, gift_voucher_service, db_session, test_service, test_practitioner):
        """Test utilisation réussie d'un bon cadeau"""
        # Créer un bon cadeau valide
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        voucher.payment_status = "paid"
        db_session.commit()
        
        # Créer une réservation de test
        booking = Booking(
            service_id=test_service.id,
            start_datetime=datetime.now() + timedelta(days=1),
            end_datetime=datetime.now() + timedelta(days=1, hours=1),
            customer_name="Client Test",
            customer_email="client@test.com",
            created_at=datetime.now()
        )
        db_session.add(booking)
        db_session.commit()
        
        # Utiliser le bon
        result = gift_voucher_service.use_voucher(voucher.voucher_number, booking.id)
        
        assert result["success"] is True
        assert result["amount_cents"] == 5000
        assert "used_at" in result
        
        # Vérifier que le bon est marqué comme utilisé
        db_session.refresh(voucher)
        assert voucher.status == GiftVoucherStatus.USED
        assert voucher.used_at is not None
        assert voucher.booking_id == booking.id
    
    def test_use_voucher_invalid(self, gift_voucher_service):
        """Test utilisation d'un bon cadeau invalide"""
        result = gift_voucher_service.use_voucher("XXXX-XXXX-XXXX", 999)
        
        assert result["valid"] is False
        assert result["error"] == "Bon cadeau non trouvé"
    
    def test_mark_voucher_as_paid(self, gift_voucher_service):
        """Test marquage d'un bon comme payé"""
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        
        updated_voucher = gift_voucher_service.mark_voucher_as_paid(
            voucher.id, 
            "pi_test_stripe_payment_intent"
        )
        
        assert updated_voucher.payment_status == "paid"
        assert updated_voucher.stripe_payment_intent_id == "pi_test_stripe_payment_intent"
    
    def test_get_vouchers_by_email_purchaser(self, gift_voucher_service):
        """Test récupération des bons par email acheteur"""
        email = "buyer@example.com"
        
        # Créer plusieurs bons pour cet email
        voucher1 = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Buyer",
            purchaser_email=email
        )
        voucher2 = gift_voucher_service.create_gift_voucher(
            amount_cents=7500,
            purchaser_name="Buyer",
            purchaser_email=email
        )
        
        # Créer un bon pour un autre email
        gift_voucher_service.create_gift_voucher(
            amount_cents=3000,
            purchaser_name="Other",
            purchaser_email="other@example.com"
        )
        
        vouchers = gift_voucher_service.get_vouchers_by_email(email)
        
        assert len(vouchers) == 2
        voucher_ids = [v.id for v in vouchers]
        assert voucher1.id in voucher_ids
        assert voucher2.id in voucher_ids
    
    def test_get_vouchers_by_email_recipient(self, gift_voucher_service):
        """Test récupération des bons par email bénéficiaire"""
        recipient_email = "recipient@example.com"
        
        voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Buyer",
            purchaser_email="buyer@example.com",
            recipient_name="Recipient",
            recipient_email=recipient_email
        )
        
        vouchers = gift_voucher_service.get_vouchers_by_email(recipient_email)
        
        assert len(vouchers) == 1
        assert vouchers[0].id == voucher.id
    
    def test_expire_old_vouchers(self, gift_voucher_service):
        """Test expiration automatique des anciens bons"""
        # Créer un bon expiré
        expired_voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="Test User",
            purchaser_email="test@example.com"
        )
        expired_voucher.expires_at = date.today() - timedelta(days=1)
        gift_voucher_service.db.commit()
        
        # Créer un bon valide
        valid_voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=3000,
            purchaser_name="Test User 2",
            purchaser_email="test2@example.com"
        )
        
        # Exécuter l'expiration
        expired_count = gift_voucher_service.expire_old_vouchers()
        
        assert expired_count == 1
        
        # Vérifier les statuts
        gift_voucher_service.db.refresh(expired_voucher)
        gift_voucher_service.db.refresh(valid_voucher)
        
        assert expired_voucher.status == GiftVoucherStatus.EXPIRED
        assert valid_voucher.status == GiftVoucherStatus.VALID
    
    def test_get_voucher_statistics(self, gift_voucher_service):
        """Test statistiques des bons cadeaux"""
        # Créer différents types de bons
        valid_voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=5000,
            purchaser_name="User 1",
            purchaser_email="user1@example.com"
        )
        valid_voucher.payment_status = "paid"
        
        used_voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=7500,
            purchaser_name="User 2",
            purchaser_email="user2@example.com"
        )
        used_voucher.status = GiftVoucherStatus.USED
        
        expired_voucher = gift_voucher_service.create_gift_voucher(
            amount_cents=3000,
            purchaser_name="User 3",
            purchaser_email="user3@example.com"
        )
        expired_voucher.status = GiftVoucherStatus.EXPIRED
        
        gift_voucher_service.db.commit()
        
        stats = gift_voucher_service.get_voucher_statistics()
        
        assert stats["total_vouchers"] == 3
        assert stats["valid_vouchers"] == 1
        assert stats["used_vouchers"] == 1
        assert stats["expired_vouchers"] == 1
        assert stats["total_valid_amount_cents"] == 5000
        assert stats["total_used_amount_cents"] == 7500
        assert stats["conversion_rate"] == 33.33333333333333  # 1/3 * 100
