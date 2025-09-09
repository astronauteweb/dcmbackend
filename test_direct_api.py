#!/usr/bin/env python3
"""Test direct de l'API questionnaire"""

from app.services.questionnaire_service import QuestionnaireService
from app.core.database import SessionLocal

def test_direct():
    db = SessionLocal()
    service = QuestionnaireService(db)
    
    print("=== Test direct du service ===")
    result = service.get_questionnaire_for_service("Spa bébé")
    
    if result:
        print(f"Type: {result.get('type')}")
        print(f"Titre: {result.get('title')}")
        print(f"Questions: {len(result.get('questions', []))}")
        for i, q in enumerate(result.get('questions', [])):
            print(f"  Q{i+1}: {q.get('text')}")
    else:
        print("Aucun questionnaire trouvé")
    
    db.close()

if __name__ == "__main__":
    test_direct()
