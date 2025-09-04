#!/usr/bin/env python3
"""
Script pour créer des données de test (catégories et services) dans la base de données.
"""

import os
import sys
from dotenv import load_dotenv

# Ajouter le répertoire app au path pour les imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.models import ServiceCategory, Service
from app.core.database import SessionLocal

def create_test_data():
    """Créer des catégories et services de test."""
    
    load_dotenv()
    
    db = SessionLocal()
    
    try:
        # Vérifier si des catégories existent déjà
        existing_categories = db.query(ServiceCategory).count()
        if existing_categories > 0:
            print(f"Il y a déjà {existing_categories} catégorie(s) dans la base de données.")
            response = input("Voulez-vous supprimer les données existantes et recommencer ? (y/N): ")
            if response.lower() == 'y':
                # Supprimer les services et catégories existants
                db.query(Service).delete()
                db.query(ServiceCategory).delete()
                db.commit()
                print("Données existantes supprimées.")
            else:
                print("Ajout des nouvelles données aux données existantes.")
        
        # Créer les catégories
        categories_data = [
            {
                "name": "Soins Prénatals",
                "slug": "prenatal",
                "description": "Massages et soins spécialement conçus pour les futures mamans",
                "display_order": 1,
                "is_active": True
            },
            {
                "name": "Soins Postnatals",
                "slug": "postnatal", 
                "description": "Soins de récupération et bien-être après l'accouchement",
                "display_order": 2,
                "is_active": True
            }
        ]
        
        created_categories = {}
        for cat_data in categories_data:
            # Vérifier si la catégorie existe déjà
            existing_cat = db.query(ServiceCategory).filter(ServiceCategory.slug == cat_data["slug"]).first()
            if existing_cat:
                print(f"Catégorie '{cat_data['name']}' existe déjà.")
                created_categories[cat_data["slug"]] = existing_cat
            else:
                category = ServiceCategory(**cat_data)
                db.add(category)
                db.flush()  # Pour obtenir l'ID
                created_categories[cat_data["slug"]] = category
                print(f"Catégorie créée: {category.name}")
        
        # Créer les services
        services_data = [
            # Services prénatals
            {
                "category_slug": "prenatal",
                "name": "Massage prénatal relaxant",
                "description": "Massage doux et sécurisé pour soulager les tensions et favoriser la détente pendant la grossesse",
                "price": 75.00,
                "duration_minutes": 60,
                "service_type": "massage",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "prenatal",
                "name": "Drainage lymphatique prénatal",
                "description": "Technique spécialisée pour réduire les œdèmes et améliorer la circulation",
                "price": 85.00,
                "duration_minutes": 75,
                "service_type": "drainage",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "prenatal",
                "name": "Forfait bien-être prénatal",
                "description": "Série de 5 massages prénatals pour un suivi complet",
                "price": 350.00,
                "duration_minutes": 60,
                "service_type": "forfait",
                "sessions_count": 5,
                "is_active": True
            },
            # Services postnatals
            {
                "category_slug": "postnatal",
                "name": "Massage de récupération post-accouchement",
                "description": "Massage thérapeutique pour aider le corps à récupérer après l'accouchement",
                "price": 80.00,
                "duration_minutes": 75,
                "service_type": "massage",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "postnatal",
                "name": "Soin du périnée",
                "description": "Accompagnement et soins spécialisés pour la rééducation périnéale",
                "price": 65.00,
                "duration_minutes": 45,
                "service_type": "soin",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "postnatal",
                "name": "Programme de récupération complète",
                "description": "Série de 6 séances combinant massage et soins spécialisés",
                "price": 420.00,
                "duration_minutes": 75,
                "service_type": "programme",
                "sessions_count": 6,
                "is_active": True
            }
        ]
        
        for service_data in services_data:
            category_slug = service_data.pop("category_slug")
            category = created_categories[category_slug]
            
            # Vérifier si le service existe déjà
            existing_service = db.query(Service).filter(
                Service.name == service_data["name"],
                Service.category_id == category.id
            ).first()
            
            if existing_service:
                print(f"Service '{service_data['name']}' existe déjà.")
            else:
                service = Service(category_id=category.id, **service_data)
                db.add(service)
                print(f"Service créé: {service.name} ({category.name})")
        
        # Sauvegarder toutes les modifications
        db.commit()
        
        # Afficher un résumé
        total_categories = db.query(ServiceCategory).count()
        total_services = db.query(Service).count()
        
        print(f"\n✅ Données de test créées avec succès!")
        print(f"📁 Total catégories: {total_categories}")
        print(f"🛍️ Total services: {total_services}")
        
        print(f"\n📋 Catégories disponibles:")
        for category in db.query(ServiceCategory).order_by(ServiceCategory.display_order).all():
            services_count = db.query(Service).filter(Service.category_id == category.id).count()
            print(f"  - {category.name} ({services_count} services)")
            
    except Exception as e:
        db.rollback()
        print(f"❌ Erreur lors de la création des données: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_test_data()
