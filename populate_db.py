#!/usr/bin/env python3
"""
Script pour peupler la base de données avec les données initiales
"""

from datetime import datetime, date, timedelta
from app.core.database import SessionLocal, engine
from app.models import (
    Base, ServiceCategory, Service, Practitioner, Room, 
    RoomType, StartupPeriodConfig, Availability, AvailabilityType
)

def create_initial_data():
    """Créer les données initiales dans la base de données"""
    db = SessionLocal()
    
    try:
        # Créer les catégories de services
        categories = [
            ServiceCategory(
                name="Pour Moman",
                slug="pour-moman",
                description="Services pour futures et jeunes mamans",
                display_order=1
            ),
            ServiceCategory(
                name="Pour Bébé",
                slug="pour-bebe",
                description="Services pour bébés de 5kg à 18 mois",
                display_order=2
            ),
            ServiceCategory(
                name="Pour Bambin",
                slug="pour-bambin",
                description="Services pour enfants de 18 mois à 6 ans",
                display_order=3
            )
        ]
        
        for category in categories:
            db.add(category)
        db.commit()
        
        # Récupérer les IDs des catégories
        moman_cat = db.query(ServiceCategory).filter_by(slug="pour-moman").first()
        bebe_cat = db.query(ServiceCategory).filter_by(slug="pour-bebe").first()
        bambin_cat = db.query(ServiceCategory).filter_by(slug="pour-bambin").first()
        
        # Créer les services selon la liste réelle
        services = [
            # Pour Moman
            Service(
                category_id=moman_cat.id,
                name="Massage prénatal",
                description="Massage relaxant pour futures mamans - 1H",
                duration_minutes=60,
                requires_practitioners=1,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=60,   # 1h après = 2h total
                price=6500,  # 65€
                room_type_required=RoomType.MASSAGE_ROOM
            ),
            Service(
                category_id=moman_cat.id,
                name="Massage prénatal duo",
                description="Pour 2 futures mamans - 1H",
                duration_minutes=60,
                requires_practitioners=2,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=60,   # 1h après = 2h total
                price=11500,  # 115€
                room_type_required=RoomType.MASSAGE_ROOM
            ),
            
            # Pour Bébé
            Service(
                category_id=bebe_cat.id,
                name="Spa bébé",
                description="De 5 kg à 18 mois - 45 MIN",
                duration_minutes=45,
                requires_practitioners=1,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=75,   # 1h15 après = 2h total
                price=5000,  # 50€
                room_type_required=RoomType.SPA_BATH_ROOM
            ),
            Service(
                category_id=bebe_cat.id,
                name="Spa bébé + massage",
                description="De 5 kg à 18 mois - 1H",
                duration_minutes=60,
                requires_practitioners=1,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=60,   # 1h après = 2h total
                price=6500,  # 65€
                room_type_required=RoomType.SPA_BATH_ROOM
            ),
            Service(
                category_id=bebe_cat.id,
                name="Spa bébé duo",
                description="2 bébés ou 1 bébé + 1 bambin - 45 MIN",
                duration_minutes=45,
                requires_practitioners=1,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=75,   # 1h15 après = 2h total
                price=9000,  # 90€
                room_type_required=RoomType.SPA_BATH_ROOM
            ),
            Service(
                category_id=bebe_cat.id,
                name="Spa bébé duo + massage",
                description="2 bébés ou 1 bébé + 1 bambin - 1H",
                duration_minutes=60,
                requires_practitioners=1,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=60,   # 1h après = 2h total
                price=11500,  # 115€
                room_type_required=RoomType.SPA_BATH_ROOM
            ),
            Service(
                category_id=bebe_cat.id,
                name="Atelier bain enveloppé",
                description="De la naissance à 1 mois - 1H30",
                duration_minutes=90,
                requires_practitioners=1,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=30,   # 30min après = 2h total
                price=7000,  # 70€
                room_type_required=RoomType.SPA_BATH_ROOM
            ),
            
            # Pour Bambin
            Service(
                category_id=bambin_cat.id,
                name="Kids spa",
                description="De 18 mois à 6 ans - 45 MIN",
                duration_minutes=45,
                requires_practitioners=1,
                buffer_before_minutes=0,   # 0h avant
                buffer_after_minutes=75,   # 1h15 après = 2h total
                price=5000,  # 50€
                room_type_required=RoomType.SPA_BATH_ROOM
            )
        ]
        
        for service in services:
            db.add(service)
        db.commit()
        
        # Créer les salles
        rooms = [
            Room(
                name="Salle Spa & Bain",
                room_type=RoomType.SPA_BATH_ROOM,
                capacity=1,
                description="Salle dédiée au spa bébé et bain enveloppé (exclusifs)"
            ),
            Room(
                name="Salle Massage",
                room_type=RoomType.MASSAGE_ROOM,
                capacity=2,  # 2 tables de massage
                description="Salle avec tables de massage"
            )
        ]
        
        for room in rooms:
            db.add(room)
        db.commit()
        
        # Créer les praticiens
        practitioners = [
            Practitioner(
                name="Marie Dubois",
                email="marie@douxcemoman.fr",
                is_active=True,
                calendar_color="#E91E63"  # Rose
            ),
            Practitioner(
                name="Sophie Martin",
                email="sophie@douxcemoman.fr", 
                is_active=True,
                calendar_color="#9C27B0"  # Violet
            )
        ]
        
        for practitioner in practitioners:
            db.add(practitioner)
        db.commit()
        
        # Configuration période de démarrage (buffers 2h)
        startup_config = StartupPeriodConfig(
            is_active=True,
            target_duration_minutes=120,  # 2 heures
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(startup_config)
        
        # Créer des disponibilités de base (Lun-Ven 9h-12h et 14h-17h)
        marie = db.query(Practitioner).filter_by(name="Marie Dubois").first()
        sophie = db.query(Practitioner).filter_by(name="Sophie Martin").first()
        
        # Disponibilités pour la semaine prochaine
        start_date = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        
        for practitioner in [marie, sophie]:
            for day_offset in range(7):  # 7 jours
                current_date = start_date + timedelta(days=day_offset)
                
                # Lundi à Vendredi seulement
                if current_date.weekday() < 5:  # 0=Lundi, 4=Vendredi
                    # Matin 9h-13h
                    morning_availability = Availability(
                        practitioner_id=practitioner.id,
                        start_datetime=current_date.replace(hour=9),
                        end_datetime=current_date.replace(hour=13),
                        type=AvailabilityType.OPEN
                    )
                    db.add(morning_availability)
                    
                    # Après-midi 14h-18h
                    afternoon_availability = Availability(
                        practitioner_id=practitioner.id,
                        start_datetime=current_date.replace(hour=14),
                        end_datetime=current_date.replace(hour=18),
                        type=AvailabilityType.OPEN
                    )
                    db.add(afternoon_availability)
        
        db.commit()
        print("✅ Base de données peuplée avec succès!")
        print(f"- {len(categories)} catégories créées")
        print(f"- {len(services)} services créés")
        print(f"- {len(rooms)} salles créées")
        print(f"- {len(practitioners)} praticiens créés")
        print("- Configuration de démarrage activée")
        print("- Disponibilités créées pour la semaine")
        
    except Exception as e:
        print(f"❌ Erreur lors du peuplement: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("🔄 Peuplement de la base de données...")
    create_initial_data()
