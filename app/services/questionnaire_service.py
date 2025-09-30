"""
Service pour la gestion des questionnaires de contre-indications
"""

import json
from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import QuestionnaireResponse, QuestionnaireType, Booking, Service


class QuestionnaireService:
    """Service pour gérer les questionnaires de contre-indications"""
    
    # Questionnaires par type de service
    QUESTIONNAIRES = {
        QuestionnaireType.PRENATAL_MASSAGE: {
            "title": "Questionnaire Massage Prénatal",
            "description": "Questionnaire de contre-indications pour le massage prénatal",
            "questions": [
                {
                    "id": "q1",
                    "text": "Êtes-vous enceinte de moins de 3 mois ?",
                    "type": "boolean",
                    "contraindication": True  # Si oui, contre-indication
                },
                {
                    "id": "q2", 
                    "text": "Avez-vous des problèmes de tension artérielle (hypertension ou hypotension sévère) ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q3",
                    "text": "Souffrez-vous de diabète gestationnel non contrôlé ?",
                    "type": "boolean", 
                    "contraindication": True
                },
                {
                    "id": "q4",
                    "text": "Avez-vous des antécédents de fausse couche récente (moins de 6 mois) ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q5",
                    "text": "Présentez-vous des saignements vaginaux ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q6",
                    "text": "Avez-vous des contractions utérines fréquentes ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q7",
                    "text": "Souffrez-vous de phlébite ou de problèmes circulatoires sévères ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q8",
                    "text": "Avez-vous une grossesse à risque diagnostiquée par votre médecin ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q9",
                    "text": "Prenez-vous des médicaments contre-indiqués avec le massage ?",
                    "type": "boolean",
                    "contraindication": True
                }
            ]
        },
        
        QuestionnaireType.SPA_BABY: {
            "title": "Questionnaire Spa Bébé",
            "description": "Questionnaire de contre-indications pour le spa bébé",
            "questions": [
                {
                    "id": "q1",
                    "text": "Votre bébé pèse-t-il moins de 5kg ?",
                    "type": "boolean",
                    "contraindication": True  # Si oui, contre-indication
                },
                {
                    "id": "q2",
                    "text": "Votre bébé a-t-il des problèmes cutanés (eczéma sévère, plaies ouvertes) ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q3",
                    "text": "Votre bébé a-t-il une infection ou de la fièvre ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q4",
                    "text": "Votre bébé a-t-il des problèmes cardiaques ou respiratoires diagnostiqués ?",
                    "type": "boolean",
                    "contraindication": True
                }
            ]
        },
        
        QuestionnaireType.WRAPPED_BATH: {
            "title": "Questionnaire Bain Enveloppé",
            "description": "Questionnaire de contre-indications pour le bain enveloppé",
            "questions": [
                {
                    "id": "q1",
                    "text": "Votre bébé a-t-il une fracture de la clavicule non consolidée ?",
                    "type": "boolean",
                    "contraindication": True  # Si oui, contre-indication
                },
                {
                    "id": "q2",
                    "text": "Votre bébé a-t-il des problèmes cutanés sévères (plaies, infections) ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q3",
                    "text": "Votre bébé a-t-il une infection ou de la fièvre ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q4",
                    "text": "Votre bébé a-t-il des problèmes respiratoires aigus ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q5",
                    "text": "Votre bébé a-t-il moins de 15 jours ?",
                    "type": "boolean",
                    "contraindication": True
                },
                {
                    "id": "q6",
                    "text": "Votre bébé présente-t-il des malformations congénitales non compatibles ?",
                    "type": "boolean",
                    "contraindication": True
                }
            ]
        }
    }
    
    # Mapping des services vers les types de questionnaires (par ID de service)
    SERVICE_ID_QUESTIONNAIRE_MAPPING = {
        1: QuestionnaireType.PRENATAL_MASSAGE,      # Massage Prénatal
        2: QuestionnaireType.PRENATAL_MASSAGE,      # Massage Prénatal Duo
        3: QuestionnaireType.SPA_BABY,              # Spa Bébé
        4: QuestionnaireType.SPA_BABY,              # Spa Bébé + Massage
        5: QuestionnaireType.SPA_BABY,              # Spa Bébé Duo
        6: QuestionnaireType.SPA_BABY,              # Spa Bébé Duo + Massage
        7: QuestionnaireType.WRAPPED_BATH,          # Bain Enveloppé
        # 8: Kids Spa - pas de questionnaire requis
    }
    
    # Mapping par nom (fallback pour compatibilité)
    SERVICE_NAME_QUESTIONNAIRE_MAPPING = {
        "Massage Prénatal": QuestionnaireType.PRENATAL_MASSAGE,
        "Massage Prénatal Duo": QuestionnaireType.PRENATAL_MASSAGE,
        "Spa Bébé": QuestionnaireType.SPA_BABY,
        "Spa Bébé + Massage": QuestionnaireType.SPA_BABY,
        "Spa Bébé Duo": QuestionnaireType.SPA_BABY,
        "Spa Bébé Duo + Massage": QuestionnaireType.SPA_BABY,
        "Bain Enveloppé": QuestionnaireType.WRAPPED_BATH,
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_questionnaire_by_service_id(self, service_id: int) -> Optional[Dict]:
        """
        Récupère le questionnaire requis pour un service par son ID
        
        Args:
            service_id: ID du service
            
        Returns:
            Dictionnaire avec le questionnaire ou None si pas requis
        """
        print(f"🔍 Recherche questionnaire pour service ID: {service_id}")
        
        questionnaire_type = self.SERVICE_ID_QUESTIONNAIRE_MAPPING.get(service_id)
        
        if not questionnaire_type:
            print(f"❌ Aucun questionnaire requis pour service ID: {service_id}")
            return None
        
        print(f"✅ Questionnaire trouvé: {questionnaire_type.value}")
        questionnaire = self.QUESTIONNAIRES.get(questionnaire_type)
        if questionnaire:
            return {
                "type": questionnaire_type.value,
                "questionnaire_type": questionnaire_type.value,
                "title": questionnaire["title"],
                "description": questionnaire["description"],
                "questions": questionnaire["questions"]
            }
        
        return None
    
    def get_questionnaire_for_service(self, service_name: str) -> Optional[Dict]:
        """
        Récupère le questionnaire requis pour un service par son nom (DEPRECATED - utiliser get_questionnaire_by_service_id)
        
        Args:
            service_name: Nom du service
            
        Returns:
            Dictionnaire avec le questionnaire ou None si pas requis
        """
        print(f"🔍 Recherche questionnaire pour service: '{service_name}'")
        
        # Recherche directe
        questionnaire_type = self.SERVICE_NAME_QUESTIONNAIRE_MAPPING.get(service_name)
        print(f"🎯 Recherche directe: {questionnaire_type}")
        
        # Si pas trouvé, recherche insensible à la casse
        if not questionnaire_type:
            print(f"🔄 Recherche insensible à la casse...")
            for mapped_name, q_type in self.SERVICE_NAME_QUESTIONNAIRE_MAPPING.items():
                if mapped_name.lower() == service_name.lower():
                    questionnaire_type = q_type
                    print(f"✅ Trouvé via recherche insensible: {mapped_name} -> {q_type}")
                    break
        
        if not questionnaire_type:
            print(f"❌ Aucun questionnaire trouvé pour: '{service_name}'")
            return None
        
        questionnaire = self.QUESTIONNAIRES.get(questionnaire_type)
        if questionnaire:
            return {
                "type": questionnaire_type.value,
                "questionnaire_type": questionnaire_type.value,
                "title": questionnaire["title"],
                "description": questionnaire["description"],
                "questions": questionnaire["questions"]
            }
        
        return None
    
    def is_questionnaire_required(self, service_name: str) -> bool:
        """
        Vérifie si un questionnaire est requis pour un service
        
        Args:
            service_name: Nom du service
            
        Returns:
            True si un questionnaire est requis
        """
        return service_name in self.SERVICE_QUESTIONNAIRE_MAPPING
    
    def evaluate_responses(self, questionnaire_type: QuestionnaireType, responses: Dict[str, bool]) -> Dict:
        """
        Évalue les réponses d'un questionnaire
        
        Args:
            questionnaire_type: Type de questionnaire
            responses: Dictionnaire des réponses {question_id: boolean}
            
        Returns:
            Dictionnaire avec le résultat de l'évaluation
        """
        questionnaire = self.QUESTIONNAIRES.get(questionnaire_type)
        
        if not questionnaire:
            return {
                "eligible": False,
                "error": "Type de questionnaire inconnu"
            }
        
        contraindications = []
        
        # Vérifier chaque question
        for question in questionnaire["questions"]:
            question_id = question["id"]
            response = responses.get(question_id)
            
            if response is None:
                return {
                    "eligible": False,
                    "error": f"Réponse manquante pour la question {question_id}"
                }
            
            # Si la question est une contre-indication et la réponse est True
            if question.get("contraindication", False) and response:
                contraindications.append({
                    "question_id": question_id,
                    "question_text": question["text"],
                    "response": response
                })
        
        # Éligible si aucune contre-indication
        eligible = len(contraindications) == 0
        
        return {
            "eligible": eligible,
            "contraindications": contraindications,
            "total_questions": len(questionnaire["questions"]),
            "responses_provided": len(responses)
        }
    
    def save_questionnaire_response(
        self,
        booking_id: int,
        questionnaire_type: QuestionnaireType,
        responses: Dict[str, bool]
    ) -> QuestionnaireResponse:
        """
        Sauvegarde une réponse de questionnaire
        
        Args:
            booking_id: ID de la réservation
            questionnaire_type: Type de questionnaire
            responses: Réponses du questionnaire
            
        Returns:
            La réponse sauvegardée
        """
        # Évaluer les réponses
        evaluation = self.evaluate_responses(questionnaire_type, responses)
        
        if "error" in evaluation:
            raise ValueError(evaluation["error"])
        
        # Vérifier si une réponse existe déjà
        existing = self.db.query(QuestionnaireResponse).filter(
            QuestionnaireResponse.booking_id == booking_id,
            QuestionnaireResponse.questionnaire_type == questionnaire_type
        ).first()
        
        if existing:
            # Mettre à jour
            existing.responses = json.dumps(responses)
            existing.is_eligible = evaluation["eligible"]
            existing.created_at = datetime.now()
            response_obj = existing
        else:
            # Créer nouveau
            response_obj = QuestionnaireResponse(
                booking_id=booking_id,
                questionnaire_type=questionnaire_type,
                responses=json.dumps(responses),
                is_eligible=evaluation["eligible"],
                created_at=datetime.now()
            )
            self.db.add(response_obj)
        
        self.db.commit()
        self.db.refresh(response_obj)
        
        return response_obj
    
    def get_questionnaire_response(self, booking_id: int) -> Optional[QuestionnaireResponse]:
        """
        Récupère la réponse de questionnaire pour une réservation
        
        Args:
            booking_id: ID de la réservation
            
        Returns:
            La réponse ou None si pas trouvée
        """
        return self.db.query(QuestionnaireResponse).filter(
            QuestionnaireResponse.booking_id == booking_id
        ).first()
    
    def get_questionnaire_response_details(self, booking_id: int) -> Optional[Dict]:
        """
        Récupère les détails complets d'une réponse de questionnaire
        
        Args:
            booking_id: ID de la réservation
            
        Returns:
            Dictionnaire avec les détails ou None
        """
        response = self.get_questionnaire_response(booking_id)
        
        if not response:
            return None
        
        # Parser les réponses JSON
        responses = json.loads(response.responses)
        
        # Récupérer le questionnaire original
        questionnaire = self.QUESTIONNAIRES.get(response.questionnaire_type)
        
        # Évaluer à nouveau pour avoir les détails
        evaluation = self.evaluate_responses(response.questionnaire_type, responses)
        
        return {
            "id": response.id,
            "booking_id": response.booking_id,
            "questionnaire_type": response.questionnaire_type.value,
            "questionnaire_title": questionnaire["title"] if questionnaire else "Questionnaire inconnu",
            "responses": responses,
            "is_eligible": response.is_eligible,
            "created_at": response.created_at.isoformat(),
            "evaluation": evaluation
        }
    
    def get_all_questionnaire_types(self) -> List[Dict]:
        """
        Retourne tous les types de questionnaires disponibles
        
        Returns:
            Liste des types de questionnaires
        """
        result = []
        
        for questionnaire_type, questionnaire_data in self.QUESTIONNAIRES.items():
            result.append({
                "type": questionnaire_type.value,
                "title": questionnaire_data["title"],
                "description": questionnaire_data["description"],
                "question_count": len(questionnaire_data["questions"]),
                "required_for_services": [
                    service for service, qtype in self.SERVICE_QUESTIONNAIRE_MAPPING.items()
                    if qtype == questionnaire_type
                ]
            })
        
        return result
    
    def validate_booking_eligibility(self, booking_id: int) -> Dict:
        """
        Valide l'éligibilité d'une réservation basée sur le questionnaire
        
        Args:
            booking_id: ID de la réservation
            
        Returns:
            Dictionnaire avec le résultat de validation
        """
        # Récupérer la réservation
        booking = self.db.query(Booking).filter(Booking.id == booking_id).first()
        
        if not booking:
            return {
                "valid": False,
                "error": "Réservation non trouvée"
            }
        
        # Vérifier si un questionnaire est requis
        service = booking.service
        if not self.is_questionnaire_required(service.name):
            return {
                "valid": True,
                "questionnaire_required": False,
                "message": "Aucun questionnaire requis pour ce service"
            }
        
        # Vérifier si le questionnaire a été rempli
        response = self.get_questionnaire_response(booking_id)
        
        if not response:
            return {
                "valid": False,
                "questionnaire_required": True,
                "questionnaire_completed": False,
                "error": "Questionnaire requis non rempli"
            }
        
        return {
            "valid": response.is_eligible,
            "questionnaire_required": True,
            "questionnaire_completed": True,
            "eligible": response.is_eligible,
            "questionnaire_type": response.questionnaire_type.value,
            "message": "Éligible pour le service" if response.is_eligible else "Non éligible - contre-indications détectées"
        }
