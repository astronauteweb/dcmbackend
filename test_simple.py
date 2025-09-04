from app.services.questionnaire_service import QuestionnaireService
from app.core.database import SessionLocal

db = SessionLocal()
service = QuestionnaireService(db)

# Test direct du mapping
print("=== Test mapping direct ===")
result = service.get_questionnaire_for_service("Spa bébé")
print(f"'Spa bébé': {'Trouvé' if result else 'Non trouvé'}")
if result:
    print(f"Type: {result['type']}")
    print(f"Titre: {result['title']}")

# Vérifier le mapping
print(f"\nMapping disponible:")
for service_name, qtype in service.SERVICE_QUESTIONNAIRE_MAPPING.items():
    print(f"  '{service_name}' -> {qtype.value}")

db.close()
