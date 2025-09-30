"""
Router pour la gestion des questionnaires de contre-indications
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, List, Optional

from app.core.database import get_db
from app.services.questionnaire_service import QuestionnaireService
from app.models import QuestionnaireType


router = APIRouter(prefix="/questionnaires", tags=["questionnaires"])


class QuestionnaireQuestion(BaseModel):
    id: str
    text: str
    type: str
    contraindication: bool


class QuestionnaireData(BaseModel):
    type: str
    questionnaire_type: str
    title: str
    description: str
    questions: List[QuestionnaireQuestion]


class QuestionnaireResponseSubmit(BaseModel):
    booking_id: int
    questionnaire_type: str
    responses: Dict[str, bool]


class QuestionnaireResponseDetails(BaseModel):
    id: int
    booking_id: int
    questionnaire_type: str
    questionnaire_title: str
    responses: Dict[str, bool]
    is_eligible: bool
    created_at: str
    evaluation: Dict


class BookingEligibilityCheck(BaseModel):
    valid: bool
    questionnaire_required: bool
    questionnaire_completed: Optional[bool] = None
    eligible: Optional[bool] = None
    questionnaire_type: Optional[str] = None
    message: str
    error: Optional[str] = None


@router.get("/types")
def get_all_questionnaire_types(db: Session = Depends(get_db)):
    """
    Retourne tous les types de questionnaires disponibles
    """
    questionnaire_service = QuestionnaireService(db)
    types = questionnaire_service.get_all_questionnaire_types()
    
    return {
        "questionnaire_types": types,
        "total_count": len(types)
    }


@router.get("/for-service-id/{service_id}")
def get_questionnaire_by_service_id(
    service_id: int,
    db: Session = Depends(get_db)
):
    """
    Récupère le questionnaire requis pour un service par son ID (RECOMMANDÉ)
    """
    questionnaire_service = QuestionnaireService(db)
    questionnaire = questionnaire_service.get_questionnaire_by_service_id(service_id)
    
    if not questionnaire:
        return {
            "questionnaire_required": False,
            "service_id": service_id,
            "message": "Aucun questionnaire requis pour ce service"
        }
    
    return {
        "questionnaire_required": True,
        "service_id": service_id,
        "questionnaire": QuestionnaireData(**questionnaire)
    }


@router.get("/for-service/{service_name}")
def get_questionnaire_for_service(
    service_name: str,
    db: Session = Depends(get_db)
):
    """
    Récupère le questionnaire requis pour un service donné par nom (DEPRECATED - utiliser /for-service-id/{service_id})
    """
    # Décoder l'URL pour gérer les caractères spéciaux
    import urllib.parse
    decoded_service_name = urllib.parse.unquote(service_name)
    
    questionnaire_service = QuestionnaireService(db)
    questionnaire = questionnaire_service.get_questionnaire_for_service(decoded_service_name)
    
    if not questionnaire:
        return {
            "questionnaire_required": False,
            "service_name": decoded_service_name,
            "message": "Aucun questionnaire requis pour ce service"
        }
    
    return {
        "questionnaire_required": True,
        "service_name": decoded_service_name,
        "questionnaire": QuestionnaireData(**questionnaire)
    }


@router.get("/required/{service_name}")
def check_questionnaire_required(
    service_name: str,
    db: Session = Depends(get_db)
):
    """
    Vérifie si un questionnaire est requis pour un service
    """
    questionnaire_service = QuestionnaireService(db)
    required = questionnaire_service.is_questionnaire_required(service_name)
    
    return {
        "service_name": service_name,
        "questionnaire_required": required
    }


@router.post("/submit")
def submit_questionnaire_response(
    request: Request,
    response_data: QuestionnaireResponseSubmit,
    db: Session = Depends(get_db)
):
    """
    Soumet une réponse de questionnaire
    """
    print(f"🔍 DEBUG: Received questionnaire submission: {response_data}")
    questionnaire_service = QuestionnaireService(db)
    
    try:
        # Convertir le type string en enum
        questionnaire_type = QuestionnaireType(response_data.questionnaire_type)
    except ValueError:
        raise HTTPException(
            status_code=400, 
            detail=f"Type de questionnaire invalide: {response_data.questionnaire_type}"
        )
    
    try:
        response = questionnaire_service.save_questionnaire_response(
            response_data.booking_id,
            questionnaire_type,
            response_data.responses
        )
        
        return {
            "success": True,
            "response_id": response.id,
            "booking_id": response.booking_id,
            "questionnaire_type": response.questionnaire_type.value,
            "is_eligible": response.is_eligible,
            "created_at": response.created_at.isoformat(),
            "message": "Éligible pour le service" if response.is_eligible else "Non éligible - contre-indications détectées"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la sauvegarde: {str(e)}")


@router.get("/response/{booking_id}")
def get_questionnaire_response(
    booking_id: int,
    db: Session = Depends(get_db)
):
    """
    Récupère la réponse de questionnaire pour une réservation
    """
    questionnaire_service = QuestionnaireService(db)
    response = questionnaire_service.get_questionnaire_response(booking_id)
    
    if not response:
        raise HTTPException(
            status_code=404, 
            detail="Aucune réponse de questionnaire trouvée pour cette réservation"
        )
    
    return {
        "id": response.id,
        "booking_id": response.booking_id,
        "questionnaire_type": response.questionnaire_type.value,
        "is_eligible": response.is_eligible,
        "created_at": response.created_at.isoformat()
    }


@router.get("/response/{booking_id}/details", response_model=QuestionnaireResponseDetails)
def get_questionnaire_response_details(
    booking_id: int,
    db: Session = Depends(get_db)
):
    """
    Récupère les détails complets d'une réponse de questionnaire
    """
    questionnaire_service = QuestionnaireService(db)
    details = questionnaire_service.get_questionnaire_response_details(booking_id)
    
    if not details:
        raise HTTPException(
            status_code=404, 
            detail="Aucune réponse de questionnaire trouvée pour cette réservation"
        )
    
    return QuestionnaireResponseDetails(**details)


@router.get("/validate-booking/{booking_id}", response_model=BookingEligibilityCheck)
def validate_booking_eligibility(
    booking_id: int,
    db: Session = Depends(get_db)
):
    """
    Valide l'éligibilité d'une réservation basée sur le questionnaire
    """
    questionnaire_service = QuestionnaireService(db)
    validation = questionnaire_service.validate_booking_eligibility(booking_id)
    
    return BookingEligibilityCheck(**validation)


@router.post("/evaluate")
def evaluate_questionnaire_responses(
    questionnaire_type: str,
    responses: Dict[str, bool],
    db: Session = Depends(get_db)
):
    """
    Évalue des réponses de questionnaire sans les sauvegarder
    """
    questionnaire_service = QuestionnaireService(db)
    
    try:
        # Convertir le type string en enum
        qtype = QuestionnaireType(questionnaire_type)
    except ValueError:
        raise HTTPException(
            status_code=400, 
            detail=f"Type de questionnaire invalide: {questionnaire_type}"
        )
    
    evaluation = questionnaire_service.evaluate_responses(qtype, responses)
    
    if "error" in evaluation:
        raise HTTPException(status_code=400, detail=evaluation["error"])
    
    return {
        "questionnaire_type": questionnaire_type,
        "evaluation": evaluation,
        "eligible": evaluation["eligible"],
        "contraindications_count": len(evaluation["contraindications"]),
        "message": "Éligible pour le service" if evaluation["eligible"] else "Non éligible - contre-indications détectées"
    }


@router.get("/prenatal-massage")
def get_prenatal_massage_questionnaire(db: Session = Depends(get_db)):
    """
    Récupère le questionnaire spécifique pour le massage prénatal
    """
    questionnaire_service = QuestionnaireService(db)
    questionnaire = questionnaire_service.get_questionnaire_for_service("Massage prénatal")
    
    if not questionnaire:
        raise HTTPException(status_code=404, detail="Questionnaire non trouvé")
    
    return QuestionnaireData(**questionnaire)


@router.get("/spa-baby")
def get_spa_baby_questionnaire(db: Session = Depends(get_db)):
    """
    Récupère le questionnaire spécifique pour le spa bébé
    """
    questionnaire_service = QuestionnaireService(db)
    questionnaire = questionnaire_service.get_questionnaire_for_service("Spa bébé")
    
    if not questionnaire:
        raise HTTPException(status_code=404, detail="Questionnaire non trouvé")
    
    return QuestionnaireData(**questionnaire)


@router.get("/wrapped-bath")
def get_wrapped_bath_questionnaire(db: Session = Depends(get_db)):
    """
    Récupère le questionnaire spécifique pour le bain enveloppé
    """
    questionnaire_service = QuestionnaireService(db)
    questionnaire = questionnaire_service.get_questionnaire_for_service("Bain enveloppé")
    
    if not questionnaire:
        raise HTTPException(status_code=404, detail="Questionnaire non trouvé")
    
    return QuestionnaireData(**questionnaire)
