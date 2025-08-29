"""
Script pour créer des données de test pour le système de réservation.
"""
from datetime import datetime, timedelta
from sqlalchemy.orm import sessionmaker
from app.db import engine
from app.models import Base, Practitioner, Service, Availability, AvailabilityType

# Créer les tables
Base.metadata.create_all(bind=engine)

# Créer une session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

try:
    # Créer les praticiens
    practitioner1 = Practitioner(
        name="Marie Dupont",
        email="marie@douxcemoman.fr",
        is_active=True,
        calendar_color="#3B82F6"
    )
    
    practitioner2 = Practitioner(
        name="Jean Martin", 
        email="jean@douxcemoman.fr",
        is_active=True,
        calendar_color="#10B981"
    )
    
    db.add(practitioner1)
    db.add(practitioner2)
    db.flush()  # Pour obtenir les IDs
    
    # Créer les services
    service_solo = Service(
        name="Massage relaxant",
        description="Massage de détente individuel",
        duration_minutes=60,
        requires_practitioners=1,
        buffer_before_minutes=0,
        buffer_after_minutes=0,
        is_active=True
    )
    
    service_joint = Service(
        name="Soin duo",
        description="Soin nécessitant 2 praticiens simultanément",
        duration_minutes=90,
        requires_practitioners=2,
        buffer_before_minutes=0,
        buffer_after_minutes=0,
        is_active=True
    )
    
    db.add(service_solo)
    db.add(service_joint)
    db.flush()
    
    # Créer les disponibilités pour cette semaine (Lundi-Vendredi 9h-17h)
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Trouver le lundi de cette semaine
    days_since_monday = today.weekday()
    monday = today - timedelta(days=days_since_monday)
    
    for day_offset in range(5):  # Lundi à Vendredi
        current_day = monday + timedelta(days=day_offset)
        start_time = current_day.replace(hour=9, minute=0)
        end_time = current_day.replace(hour=17, minute=0)
        
        # Disponibilité pour Marie
        availability1 = Availability(
            practitioner_id=practitioner1.id,
            start_datetime=start_time,
            end_datetime=end_time,
            type=AvailabilityType.OPEN,
            is_recurring=False
        )
        
        # Disponibilité pour Jean
        availability2 = Availability(
            practitioner_id=practitioner2.id,
            start_datetime=start_time,
            end_datetime=end_time,
            type=AvailabilityType.OPEN,
            is_recurring=False
        )
        
        db.add(availability1)
        db.add(availability2)
    
    db.commit()
    
    print("✅ Données de test créées avec succès!")
    print(f"- 2 praticiens: {practitioner1.name}, {practitioner2.name}")
    print(f"- 2 services: {service_solo.name} (solo), {service_joint.name} (joint)")
    print(f"- Disponibilités: Lundi-Vendredi 9h-17h pour les 2 praticiens")
    print(f"- Base de données: reservations.db")

except Exception as e:
    db.rollback()
    print(f"❌ Erreur lors de la création des données: {e}")
finally:
    db.close()
