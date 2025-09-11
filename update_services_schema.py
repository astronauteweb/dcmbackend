#!/usr/bin/env python3
"""
Script pour créer une migration Alembic pour ajouter les nouveaux champs aux services
"""

import subprocess
import sys
import os

def create_migration():
    """Créer une migration Alembic pour les nouveaux champs de service"""
    try:
        # Changer vers le répertoire du backend
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        
        # Créer la migration
        result = subprocess.run([
            sys.executable, "-m", "alembic", "revision", "--autogenerate", 
            "-m", "add_detailed_fields_to_services"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Migration créée avec succès!")
            print(result.stdout)
            
            # Appliquer la migration
            apply_result = subprocess.run([
                sys.executable, "-m", "alembic", "upgrade", "head"
            ], capture_output=True, text=True)
            
            if apply_result.returncode == 0:
                print("✅ Migration appliquée avec succès!")
                print(apply_result.stdout)
            else:
                print("❌ Erreur lors de l'application de la migration:")
                print(apply_result.stderr)
                return False
                
        else:
            print("❌ Erreur lors de la création de la migration:")
            print(result.stderr)
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

if __name__ == "__main__":
    success = create_migration()
    sys.exit(0 if success else 1)
