#!/usr/bin/env python3
"""
Script pour réinitialiser le mot de passe de l'admin du backoffice
Usage: python reset_admin_password.py
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext
from app.core.database import engine
from app.models import PractitionerUser

# Configuration du hachage des mots de passe (même que dans l'auth)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def reset_admin_password():
    """Réinitialise le mot de passe de admin@douxcemoman.fr à 'admin123'"""
    
    # Créer une session
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Trouver l'utilisateur admin
        admin_user = db.query(PractitionerUser).filter(
            PractitionerUser.email == "admin@douxcemoman.fr"
        ).first()
        
        if not admin_user:
            print("❌ Utilisateur admin@douxcemoman.fr non trouvé")
            return False
        
        # Nouveau mot de passe
        new_password = "admin123"
        hashed_password = pwd_context.hash(new_password)
        
        # Mettre à jour le mot de passe
        admin_user.password_hash = hashed_password
        admin_user.failed_login_attempts = 0  # Réinitialiser les tentatives échouées
        admin_user.locked_until = None  # Débloquer le compte si verrouillé
        
        db.commit()
        
        print(f"✅ Mot de passe réinitialisé pour {admin_user.email}")
        print(f"📧 Email: admin@douxcemoman.fr")
        print(f"🔑 Mot de passe: admin123")
        print(f"🌐 URL de connexion: http://localhost:5173/backoffice/login")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de la réinitialisation: {e}")
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    print("🔄 Réinitialisation du mot de passe admin...")
    success = reset_admin_password()
    if success:
        print("✅ Opération terminée avec succès")
    else:
        print("❌ Échec de l'opération")
        sys.exit(1)
