"""
Script pour créer deux praticiens de test dans la base de données
"""
from sqlalchemy.orm import Session
from app.db import SessionLocal, engine
from app.models import Base, Practitioner

def create_test_practitioners():
    """Crée deux praticiens de test"""
    # Créer les tables si elles n'existent pas
    Base.metadata.create_all(bind=engine)
    
    # Créer une session
    db = SessionLocal()
    
    try:
        # Vérifier combien de praticiens existent déjà
        existing_count = db.query(Practitioner).count()
        print(f"📊 Praticiens existants: {existing_count}")
        
        practitioners_to_create = [
            {
                "name": "Amet Marie",
                "email": "amet.marie@douxcemoman.fr",
                "calendar_color": "#3B82F6"
            },
            {
                "name": "Morgane Nom", 
                "email": "morgane.nom@douxcemoman.fr",
                "calendar_color": "#F59E0B"
            }
        ]
        
        created_practitioners = []
        
        for practitioner_data in practitioners_to_create:
            # Vérifier si ce praticien existe déjà
            existing = db.query(Practitioner).filter(
                Practitioner.name == practitioner_data["name"]
            ).first()
            
            if existing:
                print(f"✅ Praticien existant: ID {existing.id} - {existing.name}")
                created_practitioners.append(existing)
            else:
                # Créer le nouveau praticien
                practitioner = Practitioner(
                    name=practitioner_data["name"],
                    email=practitioner_data["email"],
                    is_active=True,
                    calendar_color=practitioner_data["calendar_color"]
                )
                
                db.add(practitioner)
                db.commit()
                db.refresh(practitioner)
                
                print(f"✅ Praticien créé: ID {practitioner.id} - {practitioner.name}")
                created_practitioners.append(practitioner)
        
        print(f"\n📋 Résumé:")
        for p in created_practitioners:
            print(f"   ID {p.id}: {p.name} ({p.email})")
        
        return created_practitioners
        
    except Exception as e:
        db.rollback()
        print(f"❌ Erreur lors de la création: {str(e)}")
        return []
        
    finally:
        db.close()

if __name__ == "__main__":
    print("🚀 Création de praticiens de test...")
    create_test_practitioners()
