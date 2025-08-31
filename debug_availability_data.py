#!/usr/bin/env python3
"""
Script pour diagnostiquer les données de disponibilité en base
"""
import sqlite3
from datetime import datetime, date
import json

def debug_availability_data():
    """Examine les données de disponibilité en base"""
    
    # Connexion à la base SQLite
    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    
    print("=== DIAGNOSTIC DISPONIBILITÉS ===\n")
    
    # 1. Lister tous les praticiens
    cursor.execute("SELECT id, name, is_active FROM practitioners")
    practitioners = cursor.fetchall()
    print("📋 PRATICIENS:")
    for p in practitioners:
        print(f"  ID {p[0]}: {p[1]} (actif: {p[2]})")
    
    print("\n" + "="*50)
    
    # 2. Lister toutes les disponibilités
    cursor.execute("""
        SELECT id, practitioner_id, start_datetime, end_datetime, 
               type, is_recurring, recurrence_pattern 
        FROM availabilities 
        ORDER BY practitioner_id, start_datetime
    """)
    availabilities = cursor.fetchall()
    
    print("📅 DISPONIBILITÉS EN BASE:")
    for avail in availabilities:
        pattern = avail[6] if avail[6] else "None"
        if pattern and pattern != "None":
            try:
                pattern_obj = json.loads(pattern)
                pattern = f"Type: {pattern_obj.get('type', 'unknown')}"
            except:
                pattern = "Pattern invalide"
        
        print(f"  ID {avail[0]} - Praticien {avail[1]}")
        print(f"    {avail[2]} -> {avail[3]}")
        print(f"    Type: {avail[4]}, Récurrent: {avail[5]}")
        print(f"    Pattern: {pattern}")
        print()
    
    print("="*50)
    
    # 3. Test spécifique pour le 31 août et 2 septembre
    test_dates = ['2025-08-31', '2025-09-02']
    
    for test_date in test_dates:
        print(f"\n🔍 TEST POUR {test_date}:")
        target_date = datetime.strptime(test_date, '%Y-%m-%d').date()
        weekday = target_date.weekday()
        weekday_names = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
        print(f"  Jour de la semaine: {weekday_names[weekday]} (index {weekday})")
        
        # Vérifier les récurrences qui pourraient s'appliquer
        cursor.execute("""
            SELECT practitioner_id, recurrence_pattern 
            FROM availabilities 
            WHERE is_recurring = 1 AND type = 'OPEN'
        """)
        recurring = cursor.fetchall()
        
        for rec in recurring:
            practitioner_id = rec[0]
            pattern_str = rec[1]
            if pattern_str:
                try:
                    pattern = json.loads(pattern_str)
                    print(f"    Praticien {practitioner_id}: {pattern}")
                    
                    # Vérifier si ce pattern s'applique à cette date
                    if pattern.get('type') == 'weekly':
                        days_of_week = pattern.get('days_of_week', [])
                        day_mapping = {
                            'monday': 0, 'tuesday': 1, 'wednesday': 2, 
                            'thursday': 3, 'friday': 4, 'saturday': 5, 'sunday': 6
                        }
                        applicable_days = [day_mapping.get(day.lower()) for day in days_of_week if day.lower() in day_mapping]
                        
                        if weekday in applicable_days:
                            print(f"      ✅ S'applique à {weekday_names[weekday]}")
                        else:
                            print(f"      ❌ Ne s'applique pas à {weekday_names[weekday]} (jours: {days_of_week})")
                    
                except Exception as e:
                    print(f"    Erreur pattern: {e}")
    
    conn.close()

if __name__ == "__main__":
    debug_availability_data()
