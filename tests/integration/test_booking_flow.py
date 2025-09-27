"""
Tests d'intégration pour le flux complet de réservation
Teste le parcours utilisateur de bout en bout
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.fixtures.services import sample_service, sample_service_category
from tests.fixtures.practitioners import sample_practitioner, practitioner_availability
from tests.fixtures.rooms import massage_room


@pytest.mark.integration
@pytest.mark.booking
class TestBookingFlow:
    """Tests du flux complet de réservation"""
    
    def test_complete_booking_flow_success(
        self,
        client: TestClient,
        db_session: Session,
        sample_service,
        sample_practitioner,
        practitioner_availability,
        massage_room
    ):
        """Test du flux complet : service → créneaux → réservation"""
        
        # 1. Récupérer les services disponibles
        response = client.get("/api/services")
        assert response.status_code == 200
        services = response.json()
        assert len(services) >= 1
        assert services[0]["id"] == sample_service.id
        
        # 2. Récupérer les créneaux disponibles
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        response = client.get(f"/api/slots?service_id={sample_service.id}&date={tomorrow}")
        assert response.status_code == 200
        slots = response.json()
        assert len(slots) > 0
        
        # Prendre le premier créneau (tous les créneaux retournés sont disponibles)
        available_slot = slots[0] if slots else None
        assert available_slot is not None, "Aucun créneau disponible trouvé"
        
        # 3. Créer la réservation
        booking_data = {
            "service_id": sample_service.id,
            "start_time": available_slot["start_time"],
            "customer_name": "Jean Dupont",
            "customer_email": "jean.dupont@example.com",
            "customer_phone": "0123456789",
            "notes": "Première visite"
        }
        
        response = client.post("/api/bookings", json=booking_data)
        assert response.status_code == 200
        
        booking = response.json()
        assert booking["id"] is not None
        assert booking["service_id"] == sample_service.id
        assert booking["customer_name"] == "Jean Dupont"
        assert booking["status"] == "pending_hold"  # En attente de paiement
        assert len(booking["practitioners"]) == 1
        assert booking["practitioners"][0]["name"] == sample_practitioner.name
    
    def test_booking_with_voucher_flow(
        self,
        client: TestClient,
        db_session: Session,
        sample_service,
        sample_practitioner,
        practitioner_availability,
        massage_room
    ):
        """Test du flux de réservation avec bon cadeau"""
        
        # 1. Créer un bon cadeau valide
        from app.models import GiftVoucher, GiftVoucherStatus
        voucher = GiftVoucher(
            voucher_number="TEST123456",
            amount_cents=sample_service.price,
            status=GiftVoucherStatus.VALID,
            purchaser_email="acheteur@example.com",
            purchaser_firstname="Marie",
            purchaser_name="Martin",
            service_id=sample_service.id
        )
        db_session.add(voucher)
        db_session.commit()
        
        # 2. Faire une réservation avec le bon cadeau
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        response = client.get(f"/api/slots?service_id={sample_service.id}&date={tomorrow}")
        slots = response.json()
        available_slot = slots[0] if slots else None
        
        booking_data = {
            "service_id": sample_service.id,
            "start_time": available_slot["start_time"],
            "customer_name": "Jean Dupont",
            "customer_email": "jean.dupont@example.com",
            "customer_phone": "0123456789",
            "voucher_number": "TEST123456"
        }
        
        response = client.post("/api/bookings", json=booking_data)
        assert response.status_code == 200
        
        booking = response.json()
        assert booking["status"] == "confirmed"  # Confirmé directement avec bon cadeau
        
        # 3. Vérifier que le bon cadeau a été utilisé
        db_session.refresh(voucher)
        assert voucher.status == GiftVoucherStatus.USED
        assert voucher.used_for_booking_id == booking["id"]
    
    def test_booking_conflict_detection(
        self,
        client: TestClient,
        db_session: Session,
        sample_service,
        sample_practitioner,
        practitioner_availability,
        massage_room
    ):
        """Test de détection des conflits de réservation"""
        
        # 1. Créer une première réservation
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        response = client.get(f"/api/slots?service_id={sample_service.id}&date={tomorrow}")
        slots = response.json()
        available_slot = slots[0] if slots else None
        
        booking_data = {
            "service_id": sample_service.id,
            "start_time": available_slot["start_time"],
            "customer_name": "Premier Client",
            "customer_email": "premier@example.com",
            "customer_phone": "0123456789"
        }
        
        response = client.post("/api/bookings", json=booking_data)
        assert response.status_code == 200
        
        # 2. Essayer de créer une deuxième réservation au même moment
        booking_data["customer_name"] = "Deuxième Client"
        booking_data["customer_email"] = "deuxieme@example.com"
        
        response = client.post("/api/bookings", json=booking_data)
        assert response.status_code == 409  # Conflit détecté
        assert "praticien" in response.json()["detail"].lower()
    
    def test_booking_without_available_room(
        self,
        client: TestClient,
        db_session: Session,
        sample_service,
        sample_practitioner,
        practitioner_availability
        # Pas de salle disponible
    ):
        """Test de réservation sans salle disponible"""
        
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        response = client.get(f"/api/slots?service_id={sample_service.id}&date={tomorrow}")
        
        # Aucun créneau ne devrait être disponible sans salle
        assert response.status_code == 200
        slots = response.json()
        # Sans salle, aucun créneau ne devrait être retourné
        assert len(slots) == 0
    
    def test_booking_validation_errors(
        self,
        client: TestClient,
        sample_service
    ):
        """Test des erreurs de validation des données de réservation"""
        
        # Email invalide
        booking_data = {
            "service_id": sample_service.id,
            "start_time": "2024-12-25T10:00:00",
            "customer_name": "Jean Dupont",
            "customer_email": "email-invalide",  # Email malformé
            "customer_phone": "0123456789"
        }
        
        response = client.post("/api/bookings", json=booking_data)
        assert response.status_code == 422  # Erreur de validation
        
        # Service inexistant
        booking_data["customer_email"] = "jean@example.com"
        booking_data["service_id"] = 99999  # Service qui n'existe pas
        
        response = client.post("/api/bookings", json=booking_data)
        assert response.status_code == 404
        assert "Service non trouvé" in response.json()["detail"]
