"""
Configuration centralisée pour l'application
"""

import os
from typing import Optional
from pathlib import Path
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

class Settings:
    """Configuration de l'application"""
    
    def __init__(self):
        # Base de données
        self.database_url: str = os.getenv("DATABASE_URL", "sqlite:///./reservations.db")
        
        # Application
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"
        self.app_name: str = "Doux ce Moman Backend"
        self.version: str = "1.0.0"
        
        # API
        self.api_v1_prefix: str = "/api"
        
        # Sécurité JWT
        self.secret_key: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production-please")
        self.algorithm: str = "HS256"
        self.access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
        self.refresh_token_expire_days: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

        # Admin UI access control: comma-separated emails allowed to access SQLAdmin
        admins_env = os.getenv("ADMIN_EMAILS", "")
        self.admin_emails = [e.strip().lower() for e in admins_env.split(",") if e.strip()]

        # Stripe
        self.stripe_secret_key: str = os.getenv("STRIPE_SECRET_KEY", "")
        self.stripe_webhook_secret: str = os.getenv("STRIPE_WEBHOOK_SECRET", "")
        self.stripe_cli_endpoint_secret: Optional[str] = os.getenv("STRIPE_CLI_ENDPOINT_SECRET")

        # Email / SMTP
        self.smtp_host: Optional[str] = os.getenv("SMTP_HOST")
        self.smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user: Optional[str] = os.getenv("SMTP_USER")
        self.smtp_password: Optional[str] = os.getenv("SMTP_PASSWORD")
        self.smtp_use_tls: bool = os.getenv("SMTP_TLS", "true").lower() == "true"
        self.email_from: str = os.getenv("EMAIL_FROM", "contact@douxcemoman.fr")
        self.email_logo_url: Optional[str] = os.getenv("EMAIL_LOGO_URL")

        # Gift voucher delivery
        self.voucher_download_base_url: Optional[str] = os.getenv("VOUCHER_DOWNLOAD_BASE_URL")


# Instance globale des settings
settings = Settings()
