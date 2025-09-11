#!/usr/bin/env python3
"""
Script pour mettre à jour les services avec les nouveaux champs et prix corrects
"""

import sqlite3
import os

def update_services_data():
    """Mettre à jour les services avec les nouvelles données"""
    
    # Chemin vers la base de données
    db_path = "reservations.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Base de données non trouvée: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. Ajouter les nouvelles colonnes si elles n'existent pas
        try:
            cursor.execute("ALTER TABLE services ADD COLUMN detailed_description TEXT")
            print("✅ Colonne detailed_description ajoutée")
        except sqlite3.OperationalError:
            print("ℹ️ Colonne detailed_description existe déjà")
            
        try:
            cursor.execute("ALTER TABLE services ADD COLUMN benefits TEXT")
            print("✅ Colonne benefits ajoutée")
        except sqlite3.OperationalError:
            print("ℹ️ Colonne benefits existe déjà")
            
        try:
            cursor.execute("ALTER TABLE services ADD COLUMN target_audience TEXT")
            print("✅ Colonne target_audience ajoutée")
        except sqlite3.OperationalError:
            print("ℹ️ Colonne target_audience existe déjà")
        
        # 2. Mettre à jour l'ordre d'affichage des catégories (Pour Bébé en premier)
        cursor.execute("UPDATE service_categories SET display_order = 1 WHERE slug = 'pour-bebe'")
        cursor.execute("UPDATE service_categories SET display_order = 2 WHERE slug = 'pour-moman'")
        cursor.execute("UPDATE service_categories SET display_order = 3 WHERE slug = 'pour-bambin'")
        print("✅ Ordre des catégories mis à jour (Pour Bébé en premier)")
        
        # 3. Mettre à jour les services avec les nouvelles données selon la liste fournie
        services_data = [
            # Pour Moman
            {
                'name': 'Massage prénatal',
                'duration_minutes': 60,
                'price': 6500,  # 65€
                'detailed_description': 'Un massage doux et adapté spécialement conçu pour les futures mamans. Techniques sécurisées pour soulager les tensions et favoriser la détente pendant la grossesse.',
                'benefits': 'Soulage les douleurs lombaires, Réduit les tensions musculaires, Améliore la circulation sanguine, Favorise le bien-être et la relaxation',
                'target_audience': 'Futures mamans à partir du 2ème trimestre'
            },
            {
                'name': 'Massage prénatal duo',
                'duration_minutes': 60,
                'price': 11500,  # 115€
                'detailed_description': 'Partagez un moment de détente privilégié avec une autre future maman. Massage simultané dans un environnement apaisant.',
                'benefits': 'Expérience partagée, Moment de complicité, Détente totale, Suivi personnalisé pour chaque future maman',
                'target_audience': 'Pour 2 futures mamans'
            },
            
            # Pour Bébé
            {
                'name': 'Spa bébé',
                'duration_minutes': 45,
                'price': 5000,  # 50€
                'detailed_description': 'Une expérience de détente aquatique unique pour votre bébé dans un environnement sécurisé et chaleureux.',
                'benefits': 'Relaxation profonde, Stimulation sensorielle douce, Détente aquatique apaisante, Moment privilégié parent-enfant',
                'target_audience': 'De 5 kg à 18 mois'
            },
            {
                'name': 'Spa bébé + massage',
                'duration_minutes': 60,
                'price': 6500,  # 65€
                'detailed_description': 'Combinaison parfaite entre les bienfaits du spa aquatique et du massage bébé pour une expérience complète de bien-être.',
                'benefits': 'Détente complète, Double bienfait spa et massage, Moment privilégié prolongé, Bien-être total pour bébé',
                'target_audience': 'De 5 kg à 18 mois'
            },
            {
                'name': 'Spa bébé duo',
                'duration_minutes': 45,
                'price': 9000,  # 90€
                'detailed_description': 'Séance de spa pour deux bébés simultanément, favorisant la socialisation tout en profitant des bienfaits de la détente aquatique.',
                'benefits': 'Expérience partagée, Moment convivial entre bébés, Prix avantageux, Détente commune',
                'target_audience': '2 bébés ou 1 bébé + 1 bambin'
            },
            {
                'name': 'Spa bébé duo + massage',
                'duration_minutes': 60,
                'price': 11500,  # 115€
                'detailed_description': 'Expérience complète spa et massage pour deux bébés, alliant détente aquatique et bienfaits du massage.',
                'benefits': 'Expérience partagée complète, Double bienfait pour chaque bébé, Moment convivial prolongé, Prix avantageux',
                'target_audience': '2 bébés ou 1 bébé + 1 bambin'
            },
            {
                'name': 'Atelier bain enveloppé',
                'duration_minutes': 90,
                'price': 7000,  # 70€
                'detailed_description': 'Technique de bain spécialisée reproduisant les sensations du ventre maternel pour apaiser et rassurer votre nouveau-né.',
                'benefits': 'Apaisement immédiat, Reproduction des sensations intra-utérines, Renforcement du lien parent-enfant, Technique douce et sécurisée',
                'target_audience': 'De la naissance à 1 mois'
            },
            
            # Pour Bambin
            {
                'name': 'Kids spa',
                'duration_minutes': 45,
                'price': 5000,  # 50€
                'detailed_description': 'Séance de spa adaptée aux bambins pour leur faire découvrir les plaisirs de la détente aquatique en toute sécurité.',
                'benefits': 'Découverte ludique de la détente, Stimulation sensorielle adaptée, Moment de plaisir aquatique, Développement de la confiance en soi',
                'target_audience': 'De 18 mois à 6 ans'
            }
        ]
        
        # Mettre à jour chaque service
        for service_data in services_data:
            cursor.execute("""
                UPDATE services 
                SET duration_minutes = ?, 
                    price = ?, 
                    detailed_description = ?, 
                    benefits = ?, 
                    target_audience = ?
                WHERE name = ?
            """, (
                service_data['duration_minutes'],
                service_data['price'],
                service_data['detailed_description'],
                service_data['benefits'],
                service_data['target_audience'],
                service_data['name']
            ))
            
            if cursor.rowcount > 0:
                print(f"✅ Service '{service_data['name']}' mis à jour")
            else:
                print(f"⚠️ Service '{service_data['name']}' non trouvé")
        
        conn.commit()
        print("✅ Toutes les modifications ont été sauvegardées")
        
        # Vérifier les résultats
        cursor.execute("SELECT name, price, duration_minutes, target_audience FROM services WHERE is_active = 1")
        services = cursor.fetchall()
        
        print("\n📋 Services mis à jour:")
        for service in services:
            name, price, duration, target = service
            price_euro = price / 100 if price else 0
            print(f"  • {name}: {duration}min - {price_euro}€ - {target or 'N/A'}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        if 'conn' in locals():
            conn.close()
        return False

if __name__ == "__main__":
    success = update_services_data()
    exit(0 if success else 1)
