#!/usr/bin/env python3
"""Test de validation Pydantic du schéma QuestionnaireResponseSubmit"""

from pydantic import ValidationError
from app.routers.questionnaires import QuestionnaireResponseSubmit

def test_pydantic_validation():
    print("=== Test Validation Pydantic ===")
    
    # Test avec booléens (devrait fonctionner)
    try:
        valid_data = {
            "booking_id": 20,
            "questionnaire_type": "spa_baby",
            "responses": {
                "q1": False,
                "q2": False,
                "q3": False,
                "q4": False
            }
        }
        
        schema = QuestionnaireResponseSubmit(**valid_data)
        print("✅ Validation avec booléens: SUCCESS")
        print(f"   Schema: {schema}")
        
    except ValidationError as e:
        print("❌ Validation avec booléens: FAILED")
        print(f"   Error: {e}")
    
    # Test avec strings (devrait échouer)
    try:
        invalid_data = {
            "booking_id": 20,
            "questionnaire_type": "spa_baby",
            "responses": {
                "q1": "false",
                "q2": "false", 
                "q3": "false",
                "q4": "false"
            }
        }
        
        schema = QuestionnaireResponseSubmit(**invalid_data)
        print("❌ Validation avec strings: SUCCESS (ne devrait pas passer)")
        print(f"   Schema: {schema}")
        
    except ValidationError as e:
        print("✅ Validation avec strings: FAILED (comme attendu)")
        print(f"   Error: {e}")

if __name__ == "__main__":
    test_pydantic_validation()
