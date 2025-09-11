# Guide de Population de la Base de Données de Production

Ce guide explique comment populer la base de données de production avec toutes les données de référence nécessaires.

## 🎯 Données qui seront créées

- **3 catégories de services** : Pour Bébé, Pour Moman, Pour Bambin
- **6 services complets** avec descriptions détaillées, bénéfices, prix corrects
- **3 praticiens** avec emails et couleurs de calendrier
- **2 salles** : Salle Spa & Bain, Salle de Massage
- **1 configuration de démarrage** pour les buffers

## 🚀 Méthode 1 : Via l'API (Recommandée)

### Étapes :

1. **Vérifier l'état de la base** :
   ```bash
   GET /api/admin/database-status
   ```

2. **Populer la base de données** :
   ```bash
   POST /api/admin/populate-database
   ```

### Exemple avec curl :

```bash
# Vérifier l'état
curl -X GET "https://votre-domaine.com/api/admin/database-status"

# Populer la base (une seule fois)
curl -X POST "https://votre-domaine.com/api/admin/populate-database"
```

### Sécurité :
- L'endpoint vérifie automatiquement s'il y a déjà des données
- Empêche la création de doublons
- Rollback automatique en cas d'erreur

## 🗄️ Méthode 2 : Via Script SQL

Si vous préférez exécuter directement du SQL :

```bash
# Connectez-vous à votre base PostgreSQL
psql -h localhost -U username -d database_name

# Exécutez le script
\i production_data.sql
```

## 🐍 Méthode 3 : Script Python Direct

```bash
# Depuis le répertoire backend
cd douxcemomanbackend
python populate_production_data.py
```

## 📋 Vérification Post-Installation

Après la population, vérifiez que tout est en place :

```bash
# Via l'API
GET /api/categories          # Doit retourner 3 catégories
GET /api/services           # Doit retourner 5 services
GET /api/rooms              # Doit retourner 2 salles
```

## ⚠️ Points Importants

1. **Une seule exécution** : Ces scripts sont conçus pour être exécutés une seule fois sur une base vide
2. **Pas de bookings** : Seules les données de référence sont créées, pas les réservations
3. **Pas de disponibilités** : Les praticiens sont créés mais sans planning (à configurer séparément)
4. **Environnement** : Assurez-vous que les variables d'environnement sont correctement configurées

## 🔧 En cas de problème

### Reset complet (DANGER) :
```bash
DELETE /api/admin/reset-reference-data?confirm=true
```

### Logs :
- Consultez les logs du serveur pour plus de détails
- Chaque création est loggée avec ✓ ou →

## 📞 Support

En cas de problème, vérifiez :
1. La connexion à la base de données
2. Les permissions de l'utilisateur DB
3. Les variables d'environnement
4. Les logs du serveur
