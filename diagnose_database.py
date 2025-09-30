#!/usr/bin/env python3
"""
Script pour diagnostiquer l'état de la base de données
"""

import sys
import os
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

# Ajouter le répertoire parent au path pour les imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal, engine
from app.models import (
    Service, ServiceCategory, Practitioner, Room, Availability, 
    Booking, StartupPeriodConfig, GiftVoucher, PractitionerUser
)

def diagnose_database():
    """Diagnostiquer l'état de la base de données"""
    print("🔍 DIAGNOSTIC DE LA BASE DE DONNÉES")
    print("=" * 50)
    
    db = SessionLocal()
    try:
        # 1. Compter les enregistrements dans chaque table
        tables_info = [
            ("ServiceCategory", ServiceCategory),
            ("Service", Service),
            ("Practitioner", Practitioner),
            ("PractitionerUser", PractitionerUser),
            ("Room", Room),
            ("Availability", Availability),
            ("Booking", Booking),
            ("StartupPeriodConfig", StartupPeriodConfig),
            ("GiftVoucher", GiftVoucher)
        ]
        
        print("\n📊 NOMBRE D'ENREGISTREMENTS PAR TABLE:")
        for table_name, model_class in tables_info:
            try:
                count = db.query(model_class).count()
                print(f"   {table_name:20}: {count:4d} enregistrements")
            except Exception as e:
                print(f"   {table_name:20}: ❌ Erreur - {str(e)}")
        
        # 2. Détails des services
        print("\n🛍️ DÉTAILS DES SERVICES:")
        services = db.query(Service).all()
        for service in services:
            print(f"   ID {service.id}: {service.name}")
            print(f"      Durée: {service.duration_minutes}min | Prix: {service.price/100 if service.price else 'N/A'}€")
            print(f"      Praticiens requis: {service.requires_practitioners}")
            print(f"      Type de salle: {service.room_type_required}")
            print()
        
        # 3. Détails des praticiens
        print("\n👩‍⚕️ DÉTAILS DES PRATICIENS:")
        practitioners = db.query(Practitioner).all()
        for pract in practitioners:
            user_account = db.query(PractitionerUser).filter(PractitionerUser.practitioner_id == pract.id).first()
            print(f"   ID {pract.id}: {pract.name}")
            print(f"      Email: {pract.email}")
            print(f"      Compte utilisateur: {'✅ Oui' if user_account else '❌ Non'}")
            if user_account:
                print(f"      Admin: {'✅ Oui' if user_account.is_admin else '❌ Non'}")
            print()
        
        # 4. Disponibilités récentes
        print("\n📅 DISPONIBILITÉS (7 prochains jours):")
        start_date = datetime.now()
        end_date = start_date + timedelta(days=7)
        
        availabilities = db.query(Availability).filter(
            Availability.start_datetime >= start_date,
            Availability.start_datetime <= end_date
        ).order_by(Availability.start_datetime).limit(10).all()
        
        if availabilities:
            for avail in availabilities:
                print(f"   {avail.practitioner.name}: {avail.start_datetime} → {avail.end_datetime}")
        else:
            print("   ⚠️ Aucune disponibilité trouvée pour les 7 prochains jours")
        
        # 5. Réservations récentes
        print("\n📋 RÉSERVATIONS RÉCENTES (10 dernières):")
        bookings = db.query(Booking).order_by(Booking.created_at.desc()).limit(10).all()
        
        if bookings:
            for booking in bookings:
                print(f"   ID {booking.id}: {booking.service.name}")
                print(f"      Client: {booking.customer_name}")
                print(f"      Date: {booking.start_datetime}")
                print(f"      Statut: {booking.status.value}")
                print()
        else:
            print("   ℹ️ Aucune réservation trouvée")
        
        # 6. Configuration de démarrage
        print("\n⚙️ CONFIGURATION DE DÉMARRAGE:")
        config = db.query(StartupPeriodConfig).first()
        if config:
            print(f"   Active: {'✅ Oui' if config.is_active else '❌ Non'}")
            print(f"   Durée cible: {config.target_duration_minutes} minutes")
        else:
            print("   ⚠️ Aucune configuration trouvée")
        
        # 7. Test de requête slots
        print("\n🎯 TEST REQUÊTE SLOTS:")
        test_date = date.today() + timedelta(days=1)
        
        # Simuler la logique de l'endpoint slots
        query = text("""
            SELECT 
                s.id as service_id,
                s.name as service_name,
                s.duration_minutes,
                s.requires_practitioners,
                COUNT(a.id) as available_slots
            FROM services s
            LEFT JOIN availabilities a ON a.start_datetime::date = :test_date
            GROUP BY s.id, s.name, s.duration_minutes, s.requires_practitioners
            ORDER BY s.id
        """)
        
        result = db.execute(query, {"test_date": test_date}).fetchall()
        
        print(f"   Date de test: {test_date}")
        for row in result:
            print(f"   Service {row.service_id} ({row.service_name}):")
            print(f"      Durée: {row.duration_minutes}min")
            print(f"      Praticiens requis: {row.requires_practitioners}")
            print(f"      Créneaux disponibles: {row.available_slots}")
            print()
        
    except Exception as e:
        print(f"❌ Erreur lors du diagnostic: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    diagnose_database()
