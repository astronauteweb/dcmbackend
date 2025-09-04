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
        self.app_name: str = "Douxce Moman Backend"
        self.version: str = "1.0.0"
        
        # API
        self.api_v1_prefix: str = "/api"


# Instance globale des settings
settings = Settings()
