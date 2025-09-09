"""
Tests pour le système de questionnaires de contre-indications
"""

import pytest
import json
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import QuestionnaireResponse, QuestionnaireType, Booking, Service, Practitioner
from app.services.questionnaire_service import QuestionnaireService
from app.core.database import get_db


class TestQuestionnaireService:
    """Tests pour le service de questionnaires"""
    
    @pytest.fixture
    def db_session(self):
        """Fixture pour la session de base de données"""
        db = next(get_db())
        yield db
        db.close()
    
    @pytest.fixture
    def questionnaire_service(self, db_session):
        """Fixture pour le service de questionnaires"""
        return QuestionnaireService(db_session)
    
    @pytest.fixture
    def prenatal_service(self, db_session):
        """Service massage prénatal pour les tests"""
        service = Service(
            name="Massage prénatal",
            duration_minutes=60,
            price=7000,
            is_active=True
        )
        db_session.add(service)
        db_session.commit()
        return service
    
    @pytest.fixture
    def spa_baby_service(self, db_session):
        """Service spa bébé pour les tests"""
        service = Service(
            name="Spa bébé",
            duration_minutes=45,
            price=6500,
            is_active=True
        )
        db_session.add(service)
        db_session.commit()
        return service
    
    @pytest.fixture
    def wrapped_bath_service(self, db_session):
        """Service bain enveloppé pour les tests"""
        service = Service(
            name="Bain enveloppé",
            duration_minutes=30,
            price=4500,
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
    
    def create_test_booking(self, db_session, service, practitioner):
        """Crée une réservation de test"""
        booking = Booking(
            service_id=service.id,
            start_datetime=datetime.now(),
            end_datetime=datetime.now(),
            customer_name="Client Test",
            customer_email="client@test.com",
            created_at=datetime.now()
        )
        db_session.add(booking)
        db_session.commit()
        return booking
    
    def test_is_questionnaire_required_prenatal(self, questionnaire_service):
        """Test vérification questionnaire requis pour massage prénatal"""
        assert questionnaire_service.is_questionnaire_required("Massage prénatal") is True
        assert questionnaire_service.is_questionnaire_required("Massage duo prénatal") is True
        assert questionnaire_service.is_questionnaire_required("Massage de la femme enceinte") is True
    
    def test_is_questionnaire_required_spa_baby(self, questionnaire_service):
        """Test vérification questionnaire requis pour spa bébé"""
        assert questionnaire_service.is_questionnaire_required("Spa bébé") is True
    
    def test_is_questionnaire_required_wrapped_bath(self, questionnaire_service):
        """Test vérification questionnaire requis pour bain enveloppé"""
        assert questionnaire_service.is_questionnaire_required("Bain enveloppé") is True
    
    def test_is_questionnaire_not_required(self, questionnaire_service):
        """Test vérification questionnaire non requis pour autres services"""
        assert questionnaire_service.is_questionnaire_required("Massage classique") is False
        assert questionnaire_service.is_questionnaire_required("Service inexistant") is False
    
    def test_get_questionnaire_for_prenatal_service(self, questionnaire_service):
        """Test récupération questionnaire pour massage prénatal"""
        questionnaire = questionnaire_service.get_questionnaire_for_service("Massage prénatal")
        
        assert questionnaire is not None
        assert questionnaire["type"] == "prenatal_massage"
        assert questionnaire["title"] == "Questionnaire Massage Prénatal"
        assert len(questionnaire["questions"]) == 9
        
        # Vérifier quelques questions spécifiques
        questions = {q["id"]: q for q in questionnaire["questions"]}
        assert "q1" in questions
        assert "moins de 3 mois" in questions["q1"]["text"]
        assert questions["q1"]["contraindication"] is True
    
    def test_get_questionnaire_for_spa_baby_service(self, questionnaire_service):
        """Test récupération questionnaire pour spa bébé"""
        questionnaire = questionnaire_service.get_questionnaire_for_service("Spa bébé")
        
        assert questionnaire is not None
        assert questionnaire["type"] == "spa_baby"
        assert questionnaire["title"] == "Questionnaire Spa Bébé"
        assert len(questionnaire["questions"]) == 4
        
        # Vérifier question sur le poids
        questions = {q["id"]: q for q in questionnaire["questions"]}
        assert "moins de 5kg" in questions["q1"]["text"]
    
    def test_get_questionnaire_for_wrapped_bath_service(self, questionnaire_service):
        """Test récupération questionnaire pour bain enveloppé"""
        questionnaire = questionnaire_service.get_questionnaire_for_service("Bain enveloppé")
        
        assert questionnaire is not None
        assert questionnaire["type"] == "wrapped_bath"
        assert questionnaire["title"] == "Questionnaire Bain Enveloppé"
        assert len(questionnaire["questions"]) == 6
        
        # Vérifier question sur fracture clavicule
        questions = {q["id"]: q for q in questionnaire["questions"]}
        assert "fracture de la clavicule" in questions["q1"]["text"]
    
    def test_get_questionnaire_for_non_required_service(self, questionnaire_service):
        """Test récupération questionnaire pour service non concerné"""
        questionnaire = questionnaire_service.get_questionnaire_for_service("Massage classique")
        assert questionnaire is None
    
    def test_evaluate_responses_prenatal_eligible(self, questionnaire_service):
        """Test évaluation réponses massage prénatal - éligible"""
        responses = {
            "q1": False,  # Pas enceinte de moins de 3 mois
            "q2": False,  # Pas de problèmes de tension
            "q3": False,  # Pas de diabète gestationnel
            "q4": False,  # Pas d'antécédents de fausse couche
            "q5": False,  # Pas de saignements
            "q6": False,  # Pas de contractions
            "q7": False,  # Pas de phlébite
            "q8": False,  # Pas de grossesse à risque
            "q9": False   # Pas de médicaments contre-indiqués
        }
        
        evaluation = questionnaire_service.evaluate_responses(
            QuestionnaireType.PRENATAL_MASSAGE, 
            responses
        )
        
        assert evaluation["eligible"] is True
        assert len(evaluation["contraindications"]) == 0
        assert evaluation["total_questions"] == 9
    
    def test_evaluate_responses_prenatal_not_eligible(self, questionnaire_service):
        """Test évaluation réponses massage prénatal - non éligible"""
        responses = {
            "q1": True,   # Enceinte de moins de 3 mois - CONTRE-INDICATION
            "q2": False,
            "q3": False,
            "q4": False,
            "q5": True,   # Saignements - CONTRE-INDICATION
            "q6": False,
            "q7": False,
            "q8": False,
            "q9": False
        }
        
        evaluation = questionnaire_service.evaluate_responses(
            QuestionnaireType.PRENATAL_MASSAGE, 
            responses
        )
        
        assert evaluation["eligible"] is False
        assert len(evaluation["contraindications"]) == 2
        
        # Vérifier les contre-indications détectées
        contraindications = {c["question_id"]: c for c in evaluation["contraindications"]}
        assert "q1" in contraindications
        assert "q5" in contraindications
    
    def test_evaluate_responses_spa_baby_eligible(self, questionnaire_service):
        """Test évaluation réponses spa bébé - éligible"""
        responses = {
            "q1": False,  # Bébé pèse plus de 5kg
            "q2": False,  # Pas de problèmes cutanés
            "q3": False,  # Pas d'infection
            "q4": False   # Pas de problèmes cardiaques
        }
        
        evaluation = questionnaire_service.evaluate_responses(
            QuestionnaireType.SPA_BABY, 
            responses
        )
        
        assert evaluation["eligible"] is True
        assert len(evaluation["contraindications"]) == 0
    
    def test_evaluate_responses_spa_baby_not_eligible(self, questionnaire_service):
        """Test évaluation réponses spa bébé - non éligible"""
        responses = {
            "q1": True,   # Bébé pèse moins de 5kg - CONTRE-INDICATION
            "q2": False,
            "q3": False,
            "q4": True    # Problèmes cardiaques - CONTRE-INDICATION
        }
        
        evaluation = questionnaire_service.evaluate_responses(
            QuestionnaireType.SPA_BABY, 
            responses
        )
        
        assert evaluation["eligible"] is False
        assert len(evaluation["contraindications"]) == 2
    
    def test_evaluate_responses_wrapped_bath_eligible(self, questionnaire_service):
        """Test évaluation réponses bain enveloppé - éligible"""
        responses = {
            "q1": False,  # Pas de fracture clavicule
            "q2": False,  # Pas de problèmes cutanés
            "q3": False,  # Pas d'infection
            "q4": False,  # Pas de problèmes respiratoires
            "q5": False,  # Plus de 15 jours
            "q6": False   # Pas de malformations
        }
        
        evaluation = questionnaire_service.evaluate_responses(
            QuestionnaireType.WRAPPED_BATH, 
            responses
        )
        
        assert evaluation["eligible"] is True
        assert len(evaluation["contraindications"]) == 0
    
    def test_evaluate_responses_missing_answer(self, questionnaire_service):
        """Test évaluation avec réponse manquante"""
        responses = {
            "q1": False,
            "q2": False
            # q3 manquant
        }
        
        evaluation = questionnaire_service.evaluate_responses(
            QuestionnaireType.SPA_BABY, 
            responses
        )
        
        assert evaluation["eligible"] is False
        assert "error" in evaluation
        assert "Réponse manquante" in evaluation["error"]
    
    def test_save_questionnaire_response_new(
        self, questionnaire_service, db_session, 
        prenatal_service, test_practitioner
    ):
        """Test sauvegarde nouvelle réponse questionnaire"""
        booking = self.create_test_booking(db_session, prenatal_service, test_practitioner)
        
        responses = {
            "q1": False, "q2": False, "q3": False, "q4": False, "q5": False,
            "q6": False, "q7": False, "q8": False, "q9": False
        }
        
        response_obj = questionnaire_service.save_questionnaire_response(
            booking.id,
            QuestionnaireType.PRENATAL_MASSAGE,
            responses
        )
        
        assert response_obj.id is not None
        assert response_obj.booking_id == booking.id
        assert response_obj.questionnaire_type == QuestionnaireType.PRENATAL_MASSAGE
        assert response_obj.is_eligible is True
        
        # Vérifier que les réponses sont bien sauvegardées
        saved_responses = json.loads(response_obj.responses)
        assert saved_responses == responses
    
    def test_save_questionnaire_response_update(
        self, questionnaire_service, db_session, 
        spa_baby_service, test_practitioner
    ):
        """Test mise à jour réponse questionnaire existante"""
        booking = self.create_test_booking(db_session, spa_baby_service, test_practitioner)
        
        # Première sauvegarde
        responses1 = {"q1": False, "q2": False, "q3": False, "q4": False}
        response_obj1 = questionnaire_service.save_questionnaire_response(
            booking.id, QuestionnaireType.SPA_BABY, responses1
        )
        original_id = response_obj1.id
        
        # Mise à jour
        responses2 = {"q1": True, "q2": False, "q3": False, "q4": False}  # Changement q1
        response_obj2 = questionnaire_service.save_questionnaire_response(
            booking.id, QuestionnaireType.SPA_BABY, responses2
        )
        
        # Vérifier que c'est le même objet mis à jour
        assert response_obj2.id == original_id
        assert response_obj2.is_eligible is False  # Maintenant non éligible
        
        saved_responses = json.loads(response_obj2.responses)
        assert saved_responses == responses2
    
    def test_get_questionnaire_response(
        self, questionnaire_service, db_session, 
        prenatal_service, test_practitioner
    ):
        """Test récupération réponse questionnaire"""
        booking = self.create_test_booking(db_session, prenatal_service, test_practitioner)
        
        # Sauvegarder une réponse
        responses = {"q1": False, "q2": True, "q3": False, "q4": False, 
                    "q5": False, "q6": False, "q7": False, "q8": False, "q9": False}
        questionnaire_service.save_questionnaire_response(
            booking.id, QuestionnaireType.PRENATAL_MASSAGE, responses
        )
        
        # Récupérer
        response = questionnaire_service.get_questionnaire_response(booking.id)
        
        assert response is not None
        assert response.booking_id == booking.id
        assert response.is_eligible is False  # q2 = True est une contre-indication
    
    def test_get_questionnaire_response_details(
        self, questionnaire_service, db_session, 
        spa_baby_service, test_practitioner
    ):
        """Test récupération détails complets réponse questionnaire"""
        booking = self.create_test_booking(db_session, spa_baby_service, test_practitioner)
        
        responses = {"q1": True, "q2": False, "q3": False, "q4": False}
        questionnaire_service.save_questionnaire_response(
            booking.id, QuestionnaireType.SPA_BABY, responses
        )
        
        details = questionnaire_service.get_questionnaire_response_details(booking.id)
        
        assert details is not None
        assert details["booking_id"] == booking.id
        assert details["questionnaire_type"] == "spa_baby"
        assert details["questionnaire_title"] == "Questionnaire Spa Bébé"
        assert details["is_eligible"] is False
        assert details["responses"] == responses
        assert "evaluation" in details
        assert len(details["evaluation"]["contraindications"]) == 1
    
    def test_validate_booking_eligibility_no_questionnaire_required(
        self, questionnaire_service, db_session, test_practitioner
    ):
        """Test validation éligibilité - pas de questionnaire requis"""
        # Service sans questionnaire requis
        service = Service(name="Massage classique", duration_minutes=60, 
                         price=5000, is_active=True)
        db_session.add(service)
        db_session.commit()
        
        booking = self.create_test_booking(db_session, service, test_practitioner)
        
        validation = questionnaire_service.validate_booking_eligibility(booking.id)
        
        assert validation["valid"] is True
        assert validation["questionnaire_required"] is False
    
    def test_validate_booking_eligibility_questionnaire_not_completed(
        self, questionnaire_service, db_session, 
        prenatal_service, test_practitioner
    ):
        """Test validation éligibilité - questionnaire requis mais non rempli"""
        booking = self.create_test_booking(db_session, prenatal_service, test_practitioner)
        
        validation = questionnaire_service.validate_booking_eligibility(booking.id)
        
        assert validation["valid"] is False
        assert validation["questionnaire_required"] is True
        assert validation["questionnaire_completed"] is False
        assert "non rempli" in validation["error"]
    
    def test_validate_booking_eligibility_eligible(
        self, questionnaire_service, db_session, 
        spa_baby_service, test_practitioner
    ):
        """Test validation éligibilité - éligible"""
        booking = self.create_test_booking(db_session, spa_baby_service, test_practitioner)
        
        # Remplir questionnaire avec réponses éligibles
        responses = {"q1": False, "q2": False, "q3": False, "q4": False}
        questionnaire_service.save_questionnaire_response(
            booking.id, QuestionnaireType.SPA_BABY, responses
        )
        
        validation = questionnaire_service.validate_booking_eligibility(booking.id)
        
        assert validation["valid"] is True
        assert validation["questionnaire_required"] is True
        assert validation["questionnaire_completed"] is True
        assert validation["eligible"] is True
    
    def test_validate_booking_eligibility_not_eligible(
        self, questionnaire_service, db_session, 
        wrapped_bath_service, test_practitioner
    ):
        """Test validation éligibilité - non éligible"""
        booking = self.create_test_booking(db_session, wrapped_bath_service, test_practitioner)
        
        # Remplir questionnaire avec contre-indications
        responses = {"q1": True, "q2": False, "q3": False, "q4": False, "q5": False, "q6": False}
        questionnaire_service.save_questionnaire_response(
            booking.id, QuestionnaireType.WRAPPED_BATH, responses
        )
        
        validation = questionnaire_service.validate_booking_eligibility(booking.id)
        
        assert validation["valid"] is False
        assert validation["questionnaire_required"] is True
        assert validation["questionnaire_completed"] is True
        assert validation["eligible"] is False
        assert "contre-indications" in validation["message"]
    
    def test_get_all_questionnaire_types(self, questionnaire_service):
        """Test récupération de tous les types de questionnaires"""
        types = questionnaire_service.get_all_questionnaire_types()
        
        assert len(types) == 3
        
        # Vérifier que tous les types sont présents
        type_values = [t["type"] for t in types]
        assert "prenatal_massage" in type_values
        assert "spa_baby" in type_values
        assert "wrapped_bath" in type_values
        
        # Vérifier les détails d'un type
        prenatal_type = next(t for t in types if t["type"] == "prenatal_massage")
        assert prenatal_type["question_count"] == 9
        assert "Massage prénatal" in prenatal_type["required_for_services"]
