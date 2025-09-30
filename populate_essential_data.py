#!/usr/bin/env python3
"""
Script pour populer la base de données avec les données essentielles uniquement.
- Catégories de services
- Services avec buffers calculés pour atteindre 2h total
- 2 praticiennes
- 2 salles
"""

import sys
import os
from datetime import datetime
from sqlalchemy.orm import Session

# Ajouter le répertoire parent au path pour les imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal, engine
from app.models import (
    Base, ServiceCategory, Service, Practitioner, Room, RoomType
)

def create_service_categories(db: Session):
    """Créer les catégories de services"""
    categories_data = [
        {
            "name": "Pour Bébé",
            "slug": "pour-bebe",
            "description": "Services dédiés aux nouveau-nés et bébés",
            "display_order": 1
        },
        {
            "name": "Pour Moman",
            "slug": "pour-moman",
            "description": "Services pour les futures et nouvelles mamans",
            "display_order": 2
        },
        {
            "name": "Pour Bambin",
            "slug": "pour-bambin",
            "description": "Services pour les bambins et jeunes enfants",
            "display_order": 3
        }
    ]
    
    created_categories = {}
    for cat_data in categories_data:
        # Vérifier si la catégorie existe déjà
        existing = db.query(ServiceCategory).filter(ServiceCategory.slug == cat_data["slug"]).first()
        if not existing:
            category = ServiceCategory(**cat_data)
            db.add(category)
            db.flush()  # Pour obtenir l'ID
            created_categories[cat_data["slug"]] = category
            print(f"✓ Catégorie créée: {category.name}")
        else:
            created_categories[cat_data["slug"]] = existing
            print(f"→ Catégorie existante: {existing.name}")
    
    return created_categories

def calculate_buffer_for_2h(duration_minutes: int) -> int:
    """Calculer le buffer après pour atteindre 2h (120 minutes) total"""
    target_total = 120  # 2 heures
    buffer_needed = target_total - duration_minutes
    return max(0, buffer_needed)  # Ne pas avoir de buffer négatif

def create_services(db: Session, categories):
    """Créer les services avec buffers calculés pour 2h total"""
    services_data = [
        # Pour Moman
        {
            "category_slug": "pour-moman",
            "name": "Massage Prénatal",
            "description": "Massage adapté aux futures mamans - 1H",
            "detailed_description": "Un massage doux et adapté spécialement conçu pour les futures mamans. Techniques sécurisées pour soulager les tensions et favoriser la détente pendant la grossesse.",
            "benefits": "Soulage les douleurs lombaires, Réduit les tensions musculaires, Améliore la circulation sanguine, Favorise le bien-être et la relaxation",
            "target_audience": "Futures mamans à partir du 2ème trimestre",
            "duration_minutes": 60,
            "requires_practitioners": 1,
            "price": 6500,  # 65€
            "room_type_required": "massage_room",
            "service_type": "individual",
            "sessions_count": 1
        },
        {
            "category_slug": "pour-moman",
            "name": "Massage Prénatal Duo",
            "description": "Pour 2 futures mamans - 1H",
            "detailed_description": "Partagez un moment de détente privilégié avec une autre future maman. Massage simultané dans un environnement apaisant.",
            "benefits": "Expérience partagée, Moment de complicité, Détente totale, Suivi personnalisé pour chaque future maman",
            "target_audience": "Pour 2 futures mamans",
            "duration_minutes": 60,
            "requires_practitioners": 2,
            "price": 11500,  # 115€
            "room_type_required": "massage_room",
            "service_type": "duo",
            "sessions_count": 1
        },
        
        # Pour Bébé
        {
            "category_slug": "pour-bebe",
            "name": "Spa Bébé",
            "description": "De 5 kg à 18 mois - 45 MIN",
            "detailed_description": "Une expérience de détente aquatique unique pour votre bébé dans un environnement sécurisé et chaleureux.",
            "benefits": "Relaxation profonde, Stimulation sensorielle douce, Détente aquatique apaisante, Moment privilégié parent-enfant",
            "target_audience": "De 5 kg à 18 mois",
            "duration_minutes": 45,
            "requires_practitioners": 1,
            "price": 5000,  # 50€
            "room_type_required": "spa_bath_room",
            "service_type": "individual",
            "sessions_count": 1
        },
        {
            "category_slug": "pour-bebe",
            "name": "Spa Bébé + Massage",
            "description": "De 5 kg à 18 mois - 1H",
            "detailed_description": "Combinaison parfaite entre les bienfaits du spa aquatique et du massage bébé pour une expérience complète de bien-être.",
            "benefits": "Détente complète, Double bienfait spa et massage, Moment privilégié prolongé, Bien-être total pour bébé",
            "target_audience": "De 5 kg à 18 mois",
            "duration_minutes": 60,
            "requires_practitioners": 1,
            "price": 6500,  # 65€
            "room_type_required": "spa_bath_room",
            "service_type": "individual",
            "sessions_count": 1
        },
        {
            "category_slug": "pour-bebe",
            "name": "Spa Bébé Duo",
            "description": "2 bébés ou 1 bébé + 1 bambin - 45 MIN",
            "detailed_description": "Séance de spa pour deux bébés simultanément, favorisant la socialisation tout en profitant des bienfaits de la détente aquatique.",
            "benefits": "Expérience partagée, Moment convivial entre bébés, Prix avantageux, Détente commune",
            "target_audience": "2 bébés ou 1 bébé + 1 bambin",
            "duration_minutes": 45,
            "requires_practitioners": 1,
            "price": 9000,  # 90€
            "room_type_required": "spa_bath_room",
            "service_type": "duo",
            "sessions_count": 1
        },
        {
            "category_slug": "pour-bebe",
            "name": "Spa Bébé Duo + Massage",
            "description": "2 bébés ou 1 bébé + 1 bambin - 1H",
            "detailed_description": "Expérience complète spa et massage pour deux bébés, alliant détente aquatique et bienfaits du massage.",
            "benefits": "Expérience partagée complète, Double bienfait pour chaque bébé, Moment convivial prolongé, Prix avantageux",
            "target_audience": "2 bébés ou 1 bébé + 1 bambin",
            "duration_minutes": 60,
            "requires_practitioners": 1,
            "price": 11500,  # 115€
            "room_type_required": "spa_bath_room",
            "service_type": "duo",
            "sessions_count": 1
        },
        {
            "category_slug": "pour-bebe",
            "name": "Bain Enveloppé",
            "description": "De la naissance à 1 mois - 1H30",
            "detailed_description": "Technique de bain spécialisée reproduisant les sensations du ventre maternel pour apaiser et rassurer votre nouveau-né.",
            "benefits": "Apaisement immédiat, Reproduction des sensations intra-utérines, Renforcement du lien parent-enfant, Technique douce et sécurisée",
            "target_audience": "De la naissance à 1 mois",
            "duration_minutes": 90,
            "requires_practitioners": 1,
            "price": 7000,  # 70€
            "room_type_required": "spa_bath_room",
            "service_type": "individual",
            "sessions_count": 1
        },
        
        # Pour Bambin
        {
            "category_slug": "pour-bambin",
            "name": "Kids Spa",
            "description": "De 18 mois à 6 ans - 45 MIN",
            "detailed_description": "Séance de spa adaptée aux bambins pour leur faire découvrir les plaisirs de la détente aquatique en toute sécurité.",
            "benefits": "Découverte ludique de la détente, Stimulation sensorielle adaptée, Moment de plaisir aquatique, Développement de la confiance en soi",
            "target_audience": "De 18 mois à 6 ans",
            "duration_minutes": 45,
            "requires_practitioners": 1,
            "price": 5000,  # 50€
            "room_type_required": "spa_bath_room",
            "service_type": "individual",
            "sessions_count": 1
        }
    ]
    
    created_services = []
    for service_data in services_data:
        category_slug = service_data.pop("category_slug")
        category = categories[category_slug]
        
        # Calculer le buffer pour atteindre 2h total
        duration = service_data["duration_minutes"]
        buffer_after = calculate_buffer_for_2h(duration)
        service_data["buffer_after_minutes"] = buffer_after
        service_data["buffer_before_minutes"] = 0  # Pas de buffer avant
        
        # Vérifier si le service existe déjà
        existing = db.query(Service).filter(
            Service.name == service_data["name"],
            Service.category_id == category.id
        ).first()
        
        if not existing:
            # Créer une copie des données pour éviter de modifier l'original
            service_data_copy = service_data.copy()
            room_type_str = service_data_copy.pop("room_type_required")
            
            # Convertir la chaîne en enum RoomType
            try:
                room_type = RoomType(room_type_str)
            except Exception:
                try:
                    room_type = RoomType[room_type_str.upper()]
                except Exception as e:
                    print(f"ERROR: Erreur lors de la conversion du type de salle '{room_type_str}': {str(e)}")
                    raise

            service = Service(
                category_id=category.id,
                room_type_required=room_type,
                **service_data_copy
            )
            db.add(service)
            db.flush()
            created_services.append(service)
            
            # Afficher les détails avec buffer calculé
            total_time = duration + buffer_after
            print(f"✓ Service créé: {service.name}")
            print(f"   Durée: {duration}min + Buffer: {buffer_after}min = Total: {total_time}min ({total_time/60:.1f}h)")
        else:
            created_services.append(existing)
            print(f"→ Service existant: {existing.name}")
    
    return created_services

def create_practitioners(db: Session):
    """Créer les 2 praticiennes"""
    practitioners_data = [
        {
            "name": "Marie Amet",
            "email": "marie.amet@douxcemoman.fr",
            "calendar_color": "#E91E63"  # Rose
        },
        {
            "name": "Morgane Darbon",
            "email": "morgane.darbon@douxcemoman.fr",
            "calendar_color": "#9C27B0"  # Violet
        }
    ]
    
    created_practitioners = []
    for pract_data in practitioners_data:
        # Vérifier si le praticien existe déjà
        existing = db.query(Practitioner).filter(Practitioner.email == pract_data["email"]).first()
        if not existing:
            practitioner = Practitioner(**pract_data)
            db.add(practitioner)
            db.flush()
            created_practitioners.append(practitioner)
            print(f"✓ Praticienne créée: {practitioner.name}")
        else:
            created_practitioners.append(existing)
            print(f"→ Praticienne existante: {existing.name}")
    
    return created_practitioners

def create_rooms(db: Session):
    """Créer les 2 salles"""
    rooms_data = [
        {
            "name": "Salle Spa & Bain",
            "room_type": RoomType.SPA_BATH_ROOM,
            "description": "Salle équipée pour les spas bébé et bains enveloppés",
            "capacity": 1
        },
        {
            "name": "Salle de Massage",
            "room_type": RoomType.MASSAGE_ROOM,
            "description": "Salle dédiée aux massages prénataux, post-nataux et bambins",
            "capacity": 1
        }
    ]
    
    created_rooms = []
    for room_data in rooms_data:
        # Vérifier si la salle existe déjà
        existing = db.query(Room).filter(
            Room.name == room_data["name"],
            Room.room_type == room_data["room_type"]
        ).first()
        
        if not existing:
            room = Room(**room_data)
            db.add(room)
            db.flush()
            created_rooms.append(room)
            print(f"✓ Salle créée: {room.name} ({room.room_type.value})")
        else:
            created_rooms.append(existing)
            print(f"→ Salle existante: {existing.name}")
    
    return created_rooms

def populate_essential_data():
    """Fonction principale pour populer les données essentielles"""
    print("🚀 POPULATION DES DONNÉES ESSENTIELLES")
    print("=" * 50)
    print("📋 Éléments à créer:")
    print("   - 3 catégories de services")
    print("   - 8 services (avec buffers pour 2h total)")
    print("   - 2 praticiennes")
    print("   - 2 salles")
    print("=" * 50)
    
    # Créer les tables si elles n'existent pas
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # 1. Créer les catégories de services
        print("\n📂 Création des catégories de services...")
        categories = create_service_categories(db)
        
        # 2. Créer les services avec buffers calculés
        print("\n🛍️ Création des services (avec buffers pour 2h total)...")
        services = create_services(db, categories)
        
        # 3. Créer les praticiennes
        print("\n👩‍⚕️ Création des praticiennes...")
        practitioners = create_practitioners(db)
        
        # 4. Créer les salles
        print("\n🏠 Création des salles...")
        rooms = create_rooms(db)
        
        # Valider toutes les modifications
        db.commit()
        
        print("\n" + "=" * 50)
        print("✅ POPULATION TERMINÉE AVEC SUCCÈS!")
        print("=" * 50)
        print(f"📊 Résumé:")
        print(f"   - {len(categories)} catégories créées")
        print(f"   - {len(services)} services créés")
        print(f"   - {len(practitioners)} praticiennes créées")
        print(f"   - {len(rooms)} salles créées")
        
        print(f"\n🕐 Buffers appliqués pour atteindre 2h total:")
        for service in services:
            total_time = service.duration_minutes + service.buffer_after_minutes
            print(f"   - {service.name}: {service.duration_minutes}min + {service.buffer_after_minutes}min = {total_time}min")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Erreur lors de la population: {str(e)}")
        import traceback
        traceback.print_exc()
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = populate_essential_data()
    sys.exit(0 if success else 1)
