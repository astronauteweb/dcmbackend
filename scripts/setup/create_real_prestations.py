#!/usr/bin/env python3
"""
Script pour créer les vraies prestations selon la liste fournie.
Catégories: Pour Moman, Pour Bébé, Pour Bambin
"""

import os
import sys
from dotenv import load_dotenv

# Ajouter le répertoire app au path pour les imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.models import ServiceCategory, Service
from app.core.database import SessionLocal

def create_real_prestations():
    """Créer les vraies catégories et prestations."""
    
    load_dotenv()
    db = SessionLocal()
    
    try:
        # Supprimer les données existantes
        print("Suppression des données existantes...")
        db.query(Service).delete()
        db.query(ServiceCategory).delete()
        db.commit()
        
        # Créer les vraies catégories
        categories_data = [
            {
                "name": "Pour Moman",
                "slug": "pour-moman",
                "description": "Soins et massages pour les futures et jeunes mamans",
                "display_order": 1,
                "is_active": True
            },
            {
                "name": "Pour Bébé",
                "slug": "pour-bebe", 
                "description": "Soins spa et massages pour les bébés de 5kg à 18 mois",
                "display_order": 2,
                "is_active": True
            },
            {
                "name": "Pour Bambin",
                "slug": "pour-bambin",
                "description": "Soins spa pour les enfants de 18 mois à 6 ans",
                "display_order": 3,
                "is_active": True
            }
        ]
        
        created_categories = {}
        for cat_data in categories_data:
            category = ServiceCategory(**cat_data)
            db.add(category)
            db.flush()  # Pour obtenir l'ID
            created_categories[cat_data["slug"]] = category
            print(f"Catégorie créée: {category.name}")
        
        # Créer les vraies prestations
        prestations_data = [
            # Pour Moman
            {
                "category_slug": "pour-moman",
                "name": "Massage prénatal",
                "description": "Massage relaxant et sécurisé pour les futures mamans",
                "price": 65,
                "duration_minutes": 60,
                "service_type": "massage",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "pour-moman",
                "name": "Massage prénatal duo",
                "description": "Séance de massage pour 2 futures mamans",
                "price": 115,
                "duration_minutes": 90,
                "service_type": "massage",
                "sessions_count": 1,
                "requires_practitioners": 2,
                "is_active": True
            },
            
            # Pour Bébé
            {
                "category_slug": "pour-bebe",
                "name": "Spa bébé",
                "description": "Séance de spa relaxante pour bébé de 5kg à 18 mois",
                "price": 50,
                "duration_minutes": 45,
                "service_type": "spa",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "pour-bebe",
                "name": "Spa bébé + massage",
                "description": "Spa bébé avec massage relaxant de 5kg à 18 mois",
                "price": 65,
                "duration_minutes": 60,
                "service_type": "spa",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "pour-bebe",
                "name": "Spa bébé duo",
                "description": "Séance spa pour 2 bébés ou 1 bébé + 1 bambin",
                "price": 90,
                "duration_minutes": 45,
                "service_type": "spa",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "pour-bebe",
                "name": "Spa bébé duo + massage",
                "description": "Spa duo avec massage pour 2 bébés ou 1 bébé + 1 bambin",
                "price": 115,
                "duration_minutes": 60,
                "service_type": "spa",
                "sessions_count": 1,
                "is_active": True
            },
            {
                "category_slug": "pour-bebe",
                "name": "Atelier bain enveloppé",
                "description": "Atelier bain enveloppé de la naissance à 1 mois",
                "price": 70,
                "duration_minutes": 90,
                "service_type": "atelier",
                "sessions_count": 1,
                "is_active": True
            },
            
            # Pour Bambin
            {
                "category_slug": "pour-bambin",
                "name": "Kids spa",
                "description": "Séance de spa pour enfants de 18 mois à 6 ans",
                "price": 50,
                "duration_minutes": 45,
                "service_type": "spa",
                "sessions_count": 1,
                "is_active": True
            }
        ]
        
        for prestation_data in prestations_data:
            category_slug = prestation_data.pop("category_slug")
            category = created_categories[category_slug]
            
            service = Service(category_id=category.id, **prestation_data)
            db.add(service)
            print(f"Prestation créée: {service.name} - {service.price}€ ({category.name})")
        
        # Sauvegarder toutes les modifications
        db.commit()
        
        # Afficher un résumé
        total_categories = db.query(ServiceCategory).count()
        total_services = db.query(Service).count()
        
        print(f"\n✅ Vraies prestations créées avec succès!")
        print(f"📁 Total catégories: {total_categories}")
        print(f"🛍️ Total prestations: {total_services}")
        
        print(f"\n📋 Prestations par catégorie:")
        for category in db.query(ServiceCategory).order_by(ServiceCategory.display_order).all():
            services_count = db.query(Service).filter(Service.category_id == category.id).count()
            print(f"\n🏷️ {category.name} ({services_count} prestations):")
            
            services = db.query(Service).filter(Service.category_id == category.id).all()
            for service in services:
                print(f"  - {service.name}: {service.price}€ ({service.duration_minutes}min)")
            
    except Exception as e:
        db.rollback()
        print(f"❌ Erreur lors de la création des prestations: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_real_prestations()
