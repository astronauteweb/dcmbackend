# Guide de Déploiement - Doux ce Moman Backend

## Configuration VPS Ubuntu 24.04

### 1. Prérequis système

```bash
# Mise à jour du système
sudo apt update && sudo apt upgrade -y

# Installation des dépendances
sudo apt install -y python3 python3-pip python3-venv nginx postgresql postgresql-contrib git
```

### 2. Configuration de la base de données PostgreSQL

```bash
# Connexion à PostgreSQL
sudo -u postgres psql

# Création de la base de données et utilisateur
CREATE DATABASE douxcemoman_db;
CREATE USER douxcemoman_user WITH PASSWORD 'votre_mot_de_passe_securise';
GRANT ALL PRIVILEGES ON DATABASE douxcemoman_db TO douxcemoman_user;
\q
```

### 3. Configuration de l'application

```bash
# Clonage du repository
git clone https://github.com/astronauteweb/douxcemomanbackend.git
cd douxcemomanbackend

# Création de l'environnement virtuel
python3 -m venv venv
source venv/bin/activate

# Installation des dépendances
pip install -r requirements.txt
```

### 4. Configuration des variables d'environnement

Créez le fichier `.env` à partir de `.env.example` :

```bash
cp .env.example .env
nano .env
```

**Configuration minimale pour la production :**

```env
# Base de données PostgreSQL
DATABASE_URL=postgresql://douxcemoman_user:votre_mot_de_passe_securise@localhost:5432/douxcemoman_db

# Application
DEBUG=false
SECRET_KEY=votre-cle-secrete-super-longue-et-aleatoire
JWT_SECRET_KEY=votre-cle-jwt-super-longue-et-aleatoire
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS (remplacez par votre domaine)
CORS_ORIGINS=https://votre-domaine.com,https://www.votre-domaine.com

# Logs
LOG_LEVEL=INFO
```

### 5. Migration de la base de données

```bash
# Activation de l'environnement virtuel
source venv/bin/activate

# Exécution des migrations Alembic
alembic upgrade head

# Création d'un utilisateur praticien de test (optionnel)
python create_test_user.py
```

### 6. Configuration Nginx

Créez le fichier de configuration Nginx :

```bash
sudo nano /etc/nginx/sites-available/douxcemoman-backend
```

Contenu du fichier :

```nginx
server {
    listen 80;
    server_name votre-domaine.com www.votre-domaine.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Activation du site :

```bash
sudo ln -s /etc/nginx/sites-available/douxcemoman-backend /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 7. Configuration du service systemd

Créez le fichier de service :

```bash
sudo nano /etc/systemd/system/douxcemoman-backend.service
```

Contenu :

```ini
[Unit]
Description=Doux ce Moman Backend API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/douxcemomanbackend
Environment=PATH=/path/to/douxcemomanbackend/venv/bin
ExecStart=/path/to/douxcemomanbackend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Activation du service :

```bash
sudo systemctl daemon-reload
sudo systemctl enable douxcemoman-backend
sudo systemctl start douxcemoman-backend
sudo systemctl status douxcemoman-backend
```

### 8. SSL avec Let's Encrypt (recommandé)

```bash
# Installation de Certbot
sudo apt install certbot python3-certbot-nginx

# Obtention du certificat SSL
sudo certbot --nginx -d votre-domaine.com -d www.votre-domaine.com
```

### 9. Vérification du déploiement

```bash
# Vérification des logs
sudo journalctl -u douxcemoman-backend -f

# Test de l'API
curl http://votre-domaine.com/api/health
```

## Sécurité importante

1. **Changez absolument** les clés secrètes dans le fichier `.env`
2. Utilisez des mots de passe forts pour PostgreSQL
3. Configurez un firewall (ufw)
4. Mettez en place des sauvegardes régulières de la base de données

## Dépannage

### Erreurs courantes

1. **Erreur de connexion à la base de données** : Vérifiez la `DATABASE_URL` dans `.env`
2. **Erreur 500** : Consultez les logs avec `sudo journalctl -u douxcemoman-backend`
3. **Problème CORS** : Vérifiez la configuration `CORS_ORIGINS`

### Commandes utiles

```bash
# Redémarrer le service
sudo systemctl restart douxcemoman-backend

# Voir les logs en temps réel
sudo journalctl -u douxcemoman-backend -f

# Tester la configuration Nginx
sudo nginx -t

# Recharger Nginx
sudo systemctl reload nginx
```
