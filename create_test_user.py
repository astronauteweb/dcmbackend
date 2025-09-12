#!/usr/bin/env python3
"""
Script pour créer un utilisateur praticien de test pour le back office.
"""

import sys
import os
from sqlalchemy.orm import Session
from datetime import datetime

# Ajouter le répertoire parent au path pour les imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.models import Practitioner, PractitionerUser
from app.services.auth_service import AuthService

def create_test_user():
    """Créer un utilisateur praticien de test."""
    db = SessionLocal()
    auth_service = AuthService()
    
    try:
        # Vérifier si un praticien existe déjà
        practitioner = db.query(Practitioner).first()
        
        if not practitioner:
            print("Aucun praticien trouvé. Création d'un praticien de test...")
            practitioner = Practitioner(
                name="Marie Dubois",
                email="marie.dubois@douxcemoman.fr",
                is_active=True,
                calendar_color="#3B82F6"
            )
            db.add(practitioner)
            db.commit()
            db.refresh(practitioner)
            print(f"Praticien créé: {practitioner.name} (ID: {practitioner.id})")
        else:
            print(f"Praticien existant trouvé: {practitioner.name} (ID: {practitioner.id})")
        
        # Vérifier si l'utilisateur existe déjà
        existing_user = db.query(PractitionerUser).filter(
            PractitionerUser.practitioner_id == practitioner.id
        ).first()
        
        if existing_user:
            print(f"Utilisateur existant trouvé: {existing_user.email}")
            return
        
        # Créer l'utilisateur praticien
        email = "marie.dubois@douxcemoman.fr"
        password = "test123"  # Mot de passe simple pour les tests
        
        print(f"Création de l'utilisateur pour {practitioner.name}...")
        
        user = auth_service.create_practitioner_user(
            db=db,
            practitioner_id=practitioner.id,
            email=email,
            password=password
        )
        
        print("✅ Utilisateur praticien créé avec succès!")
        print(f"   Email: {email}")
        print(f"   Mot de passe: {password}")
        print(f"   Praticien: {practitioner.name}")
        print(f"   ID utilisateur: {user.id}")
        print("\nVous pouvez maintenant vous connecter au back office avec ces identifiants.")
        
    except Exception as e:
        print(f"❌ Erreur lors de la création de l'utilisateur: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_test_user()
