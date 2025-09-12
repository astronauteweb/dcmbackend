import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json

from app.main import app
from app.core.database import get_db
from app.models import Practitioner, Booking, Service, ServiceCategory, BookingStatus
from app.models import PractitionerUser, AuthSession
from app.services.auth_service import AuthService

client = TestClient(app)


class TestBackofficeEndpoints:
    """Tests pour les endpoints du back office praticiens."""
    
    @pytest.fixture
    def db_session(self):
        """Session de base de données pour les tests."""
        # Cette fixture devrait être configurée avec une base de données de test
        pass
    
    @pytest.fixture
    def test_practitioner(self, db_session: Session):
        """Créer un praticien de test."""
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
    def test_user(self, db_session: Session, test_practitioner: Practitioner):
        """Créer un utilisateur praticien de test."""
        auth_service = AuthService()
        user = auth_service.create_user(
            db=db_session,
            practitioner_id=test_practitioner.id,
            email="test@example.com",
            password="testpass123"
        )
        return user
    
    @pytest.fixture
    def auth_headers(self, db_session: Session, test_user: PractitionerUser):
        """Obtenir les en-têtes d'authentification pour les tests."""
        auth_service = AuthService()
        
        # Créer un token d'accès
        access_token = auth_service.create_access_token(
            data={"sub": str(test_user.id)}
        )
        
        return {"Authorization": f"Bearer {access_token}"}
    
    @pytest.fixture
    def test_service(self, db_session: Session):
        """Créer un service de test."""
        category = ServiceCategory(name="Test Category")
        db_session.add(category)
        db_session.commit()
        
        service = Service(
            category_id=category.id,
            name="Test Service",
            duration_minutes=60,
            requires_practitioners=1
        )
        db_session.add(service)
        db_session.commit()
        db_session.refresh(service)
        return service
    
    @pytest.fixture
    def test_booking(self, db_session: Session, test_practitioner: Practitioner, test_service: Service):
        """Créer une réservation de test."""
        booking = Booking(
            service_id=test_service.id,
            start_datetime=datetime.now() + timedelta(days=1),
            end_datetime=datetime.now() + timedelta(days=1, hours=1),
            status=BookingStatus.CONFIRMED,
            customer_name="Test Customer",
            customer_email="customer@example.com",
            customer_phone="0123456789"
        )
        db_session.add(booking)
        db_session.commit()
        
        # Associer le praticien à la réservation
        booking.practitioners.append(test_practitioner)
        db_session.commit()
        db_session.refresh(booking)
        return booking

    def test_get_practitioner_bookings_success(self, auth_headers, test_booking):
        """Test de récupération des réservations du praticien."""
        response = client.get("/api/backoffice/bookings", headers=auth_headers)
        
        assert response.status_code == 200
        bookings = response.json()
        assert isinstance(bookings, list)
        assert len(bookings) >= 1
        
        # Vérifier la structure de la réponse
        booking = bookings[0]
        assert "id" in booking
        assert "service_id" in booking
        assert "start_time" in booking
        assert "end_time" in booking
        assert "status" in booking
        assert "customer_name" in booking
        assert "customer_email" in booking
        assert "customer_phone" in booking
        assert "practitioners" in booking

    def test_get_practitioner_bookings_unauthorized(self):
        """Test d'accès non autorisé aux réservations."""
        response = client.get("/api/backoffice/bookings")
        assert response.status_code == 401

    def test_get_practitioner_bookings_with_date_filter(self, auth_headers, test_booking):
        """Test de filtrage des réservations par date."""
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        response = client.get(
            f"/api/backoffice/bookings?start_date={tomorrow}&end_date={tomorrow}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        bookings = response.json()
        assert isinstance(bookings, list)

    def test_get_booking_detail_success(self, auth_headers, test_booking):
        """Test de récupération des détails d'une réservation."""
        response = client.get(
            f"/api/backoffice/bookings/{test_booking.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        booking = response.json()
        assert booking["id"] == test_booking.id
        assert booking["customer_name"] == test_booking.customer_name

    def test_get_booking_detail_not_found(self, auth_headers):
        """Test de récupération d'une réservation inexistante."""
        response = client.get("/api/backoffice/bookings/99999", headers=auth_headers)
        assert response.status_code == 404

    def test_get_booking_detail_unauthorized(self, test_booking):
        """Test d'accès non autorisé aux détails d'une réservation."""
        response = client.get(f"/api/backoffice/bookings/{test_booking.id}")
        assert response.status_code == 401

    def test_update_booking_notes_success(self, auth_headers, test_booking):
        """Test de mise à jour des notes d'une réservation."""
        new_notes = "Notes mises à jour pour les tests"
        
        response = client.put(
            f"/api/backoffice/bookings/{test_booking.id}/notes",
            headers=auth_headers,
            json={"notes": new_notes}
        )
        
        assert response.status_code == 200
        assert "message" in response.json()

    def test_update_booking_notes_not_found(self, auth_headers):
        """Test de mise à jour des notes d'une réservation inexistante."""
        response = client.put(
            "/api/backoffice/bookings/99999/notes",
            headers=auth_headers,
            json={"notes": "Test notes"}
        )
        assert response.status_code == 404

    def test_cancel_booking_success(self, auth_headers, test_booking):
        """Test d'annulation d'une réservation."""
        response = client.delete(
            f"/api/backoffice/bookings/{test_booking.id}",
            headers=auth_headers,
            json={"reason": "Test cancellation"}
        )
        
        assert response.status_code == 200
        assert "message" in response.json()

    def test_cancel_booking_not_found(self, auth_headers):
        """Test d'annulation d'une réservation inexistante."""
        response = client.delete(
            "/api/backoffice/bookings/99999",
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_cancel_already_canceled_booking(self, auth_headers, db_session, test_booking):
        """Test d'annulation d'une réservation déjà annulée."""
        # Annuler la réservation d'abord
        test_booking.status = BookingStatus.CANCELED
        db_session.commit()
        
        response = client.delete(
            f"/api/backoffice/bookings/{test_booking.id}",
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_get_dashboard_stats_success(self, auth_headers, test_booking):
        """Test de récupération des statistiques du tableau de bord."""
        response = client.get("/api/backoffice/dashboard/stats", headers=auth_headers)
        
        assert response.status_code == 200
        stats = response.json()
        
        # Vérifier la structure de la réponse
        assert "today_bookings" in stats
        assert "week_bookings" in stats
        assert "month_bookings" in stats
        assert "canceled_bookings" in stats
        assert "practitioner_name" in stats
        
        # Vérifier les types
        assert isinstance(stats["today_bookings"], int)
        assert isinstance(stats["week_bookings"], int)
        assert isinstance(stats["month_bookings"], int)
        assert isinstance(stats["canceled_bookings"], int)
        assert isinstance(stats["practitioner_name"], str)

    def test_get_dashboard_stats_unauthorized(self):
        """Test d'accès non autorisé aux statistiques."""
        response = client.get("/api/backoffice/dashboard/stats")
        assert response.status_code == 401

    def test_practitioner_isolation(self, db_session, auth_headers):
        """Test que les praticiens ne voient que leurs propres réservations."""
        # Créer un autre praticien et une réservation
        other_practitioner = Practitioner(
            name="Other Practitioner",
            email="other@example.com",
            is_active=True
        )
        db_session.add(other_practitioner)
        db_session.commit()
        
        # Créer un service pour la réservation
        category = ServiceCategory(name="Other Category")
        db_session.add(category)
        db_session.commit()
        
        service = Service(
            category_id=category.id,
            name="Other Service",
            duration_minutes=30,
            requires_practitioners=1
        )
        db_session.add(service)
        db_session.commit()
        
        # Créer une réservation pour l'autre praticien
        other_booking = Booking(
            service_id=service.id,
            start_datetime=datetime.now() + timedelta(days=2),
            end_datetime=datetime.now() + timedelta(days=2, hours=1),
            status=BookingStatus.CONFIRMED,
            customer_name="Other Customer",
            customer_email="other@example.com",
            customer_phone="9876543210"
        )
        db_session.add(other_booking)
        db_session.commit()
        
        other_booking.practitioners.append(other_practitioner)
        db_session.commit()
        
        # Vérifier que le praticien actuel ne voit pas cette réservation
        response = client.get("/api/backoffice/bookings", headers=auth_headers)
        assert response.status_code == 200
        
        bookings = response.json()
        booking_ids = [b["id"] for b in bookings]
        assert other_booking.id not in booking_ids

    def test_audit_logging(self, auth_headers, test_booking, db_session):
        """Test que les actions sont correctement loggées."""
        # Effectuer une action qui devrait être loggée
        response = client.get("/api/backoffice/bookings", headers=auth_headers)
        assert response.status_code == 200
        
        # Vérifier qu'un log d'audit a été créé
        from app.models.auth import AuditLog
        audit_logs = db_session.query(AuditLog).filter(
            AuditLog.action == "VIEW_BOOKINGS"
        ).all()
        
        assert len(audit_logs) > 0
        log = audit_logs[-1]  # Le plus récent
        assert log.success is True
        assert "VIEW_BOOKINGS" in log.action

    def test_invalid_date_format(self, auth_headers):
        """Test de gestion des formats de date invalides."""
        response = client.get(
            "/api/backoffice/bookings?start_date=invalid-date",
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_booking_notes_persistence(self, auth_headers, test_booking, db_session):
        """Test que les notes sont correctement persistées."""
        new_notes = "Notes de test persistantes"
        
        # Mettre à jour les notes
        response = client.put(
            f"/api/backoffice/bookings/{test_booking.id}/notes",
            headers=auth_headers,
            json={"notes": new_notes}
        )
        assert response.status_code == 200
        
        # Vérifier que les notes ont été sauvegardées
        db_session.refresh(test_booking)
        assert test_booking.notes == new_notes
        
        # Vérifier via l'API
        response = client.get(
            f"/api/backoffice/bookings/{test_booking.id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        booking_data = response.json()
        assert booking_data["notes"] == new_notes


class TestBackofficeIntegration:
    """Tests d'intégration pour le back office."""
    
    def test_complete_workflow(self, auth_headers, test_booking):
        """Test du workflow complet du back office."""
        # 1. Récupérer les statistiques
        stats_response = client.get("/api/backoffice/dashboard/stats", headers=auth_headers)
        assert stats_response.status_code == 200
        
        # 2. Lister les réservations
        bookings_response = client.get("/api/backoffice/bookings", headers=auth_headers)
        assert bookings_response.status_code == 200
        bookings = bookings_response.json()
        assert len(bookings) > 0
        
        # 3. Voir les détails d'une réservation
        booking_id = bookings[0]["id"]
        detail_response = client.get(
            f"/api/backoffice/bookings/{booking_id}",
            headers=auth_headers
        )
        assert detail_response.status_code == 200
        
        # 4. Mettre à jour les notes
        notes_response = client.put(
            f"/api/backoffice/bookings/{booking_id}/notes",
            headers=auth_headers,
            json={"notes": "Workflow test notes"}
        )
        assert notes_response.status_code == 200
        
        # 5. Vérifier que les notes ont été mises à jour
        updated_detail = client.get(
            f"/api/backoffice/bookings/{booking_id}",
            headers=auth_headers
        )
        assert updated_detail.status_code == 200
        assert updated_detail.json()["notes"] == "Workflow test notes"

    def test_error_handling(self, auth_headers):
        """Test de la gestion d'erreurs."""
        # Test avec un ID de réservation invalide
        response = client.get("/api/backoffice/bookings/invalid", headers=auth_headers)
        assert response.status_code == 422  # Validation error
        
        # Test avec un ID inexistant
        response = client.get("/api/backoffice/bookings/99999", headers=auth_headers)
        assert response.status_code == 404

    def test_concurrent_access(self, auth_headers, test_booking):
        """Test d'accès concurrent aux réservations."""
        # Simuler plusieurs requêtes simultanées
        import concurrent.futures
        
        def get_booking():
            return client.get(
                f"/api/backoffice/bookings/{test_booking.id}",
                headers=auth_headers
            )
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(get_booking) for _ in range(5)]
            results = [future.result() for future in futures]
        
        # Toutes les requêtes devraient réussir
        for response in results:
            assert response.status_code == 200


class TestBackofficeSecurity:
    """Tests de sécurité pour le back office."""
    
    def test_sql_injection_protection(self, auth_headers):
        """Test de protection contre l'injection SQL."""
        malicious_input = "'; DROP TABLE bookings; --"
        
        response = client.get(
            f"/api/backoffice/bookings?start_date={malicious_input}",
            headers=auth_headers
        )
        # Devrait retourner une erreur de validation, pas exécuter le SQL
        assert response.status_code == 400

    def test_xss_protection(self, auth_headers, test_booking):
        """Test de protection contre XSS."""
        xss_payload = "<script>alert('xss')</script>"
        
        response = client.put(
            f"/api/backoffice/bookings/{test_booking.id}/notes",
            headers=auth_headers,
            json={"notes": xss_payload}
        )
        
        # La requête devrait réussir mais le contenu être échappé
        assert response.status_code == 200

    def test_rate_limiting_simulation(self, auth_headers):
        """Test de simulation de limitation de taux."""
        # Faire plusieurs requêtes rapidement
        responses = []
        for _ in range(10):
            response = client.get("/api/backoffice/bookings", headers=auth_headers)
            responses.append(response)
        
        # Toutes devraient réussir dans un environnement de test
        # En production, il pourrait y avoir une limitation
        for response in responses:
            assert response.status_code in [200, 429]  # 429 = Too Many Requests

    def test_authorization_boundary(self, db_session):
        """Test des limites d'autorisation."""
        # Créer un utilisateur inactif
        practitioner = Practitioner(
            name="Inactive Practitioner",
            email="inactive@example.com",
            is_active=False
        )
        db_session.add(practitioner)
        db_session.commit()
        
        auth_service = AuthService()
        inactive_user = auth_service.create_user(
            db=db_session,
            practitioner_id=practitioner.id,
            email="inactive@example.com",
            password="testpass123"
        )
        
        # Désactiver l'utilisateur
        inactive_user.is_active = False
        db_session.commit()
        
        # Créer un token pour cet utilisateur
        access_token = auth_service.create_access_token(
            data={"sub": str(inactive_user.id)}
        )
        
        headers = {"Authorization": f"Bearer {access_token}"}
        
        # L'accès devrait être refusé
        response = client.get("/api/backoffice/bookings", headers=headers)
        assert response.status_code == 401
