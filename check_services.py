#!/usr/bin/env python3
"""
Script pour vérifier les noms exacts des services dans la base de données
"""

import sqlite3
import os

def check_services():
    """Vérifier les services existants"""
    
    db_path = "reservations.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Base de données non trouvée: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Récupérer tous les services avec leurs catégories
        cursor.execute("""
            SELECT s.id, s.name, s.duration_minutes, s.price, sc.name as category_name, sc.slug
            FROM services s
            JOIN service_categories sc ON s.category_id = sc.id
            WHERE s.is_active = 1
            ORDER BY sc.display_order, s.name
        """)
        
        services = cursor.fetchall()
        
        print("📋 Services existants dans la base de données:")
        for service in services:
            id, name, duration, price, category, slug = service
            price_euro = price / 100 if price else 0
            print(f"  ID: {id} | '{name}' | {duration}min | {price_euro}€ | Catégorie: {category} ({slug})")
        
        conn.close()
        return services
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        if 'conn' in locals():
            conn.close()
        return False

if __name__ == "__main__":
    check_services()
