"""
Service pour la gestion des buffers 2h pour début d'activité
"""

from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.models import Service, StartupPeriodConfig
from app.core.config import settings


class BufferService:
    """Service pour gérer les buffers de 2h pour le début d'activité"""
    
    # Durée cible en minutes pour le début d'activité
    STARTUP_TARGET_DURATION_MINUTES = 120  # 2 heures
    
    def __init__(self, db: Session):
        self.db = db
    
    def calculate_startup_buffer(self, service: Service) -> int:
        """
        Calcule le buffer nécessaire pour atteindre 2h total
        
        Args:
            service: Le service pour lequel calculer le buffer
            
        Returns:
            Buffer en minutes (0 si période de démarrage désactivée ou service > 2h)
        """
        if not self.is_startup_period_active():
            return 0
        
        # Si le service dure déjà 2h ou plus, pas de buffer supplémentaire
        if service.duration_minutes >= self.STARTUP_TARGET_DURATION_MINUTES:
            return 0
        
        # Buffer = 2h - durée du service
        buffer_needed = self.STARTUP_TARGET_DURATION_MINUTES - service.duration_minutes
        
        return buffer_needed
    
    def get_effective_duration_with_startup_buffer(self, service: Service) -> int:
        """
        Retourne la durée effective du service avec le buffer de démarrage
        
        Args:
            service: Le service
            
        Returns:
            Durée effective en minutes
        """
        base_duration = service.duration_minutes
        startup_buffer = self.calculate_startup_buffer(service)
        
        return base_duration + startup_buffer
    
    def calculate_end_time_with_startup_buffer(
        self, 
        service: Service, 
        start_time: datetime
    ) -> datetime:
        """
        Calcule l'heure de fin en tenant compte du buffer de démarrage
        
        Args:
            service: Le service
            start_time: Heure de début
            
        Returns:
            Heure de fin avec buffer
        """
        effective_duration = self.get_effective_duration_with_startup_buffer(service)
        return start_time + timedelta(minutes=effective_duration)
    
    def is_startup_period_active(self) -> bool:
        """
        Vérifie si la période de démarrage (buffers 2h) est active
        
        Returns:
            True si la période de démarrage est active
        """
        config = self._get_startup_config()
        return config.is_active if config else True
    
    def set_startup_period_active(self, active: bool) -> None:
        """
        Active ou désactive la période de démarrage
        
        Args:
            active: True pour activer, False pour désactiver
        """
        config = self._get_startup_config()
        if config:
            config.is_active = active
            config.updated_at = datetime.now()
        else:
            config = StartupPeriodConfig(
                is_active=active,
                target_duration_minutes=self.STARTUP_TARGET_DURATION_MINUTES,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            self.db.add(config)
        
        self.db.commit()
    
    def _get_startup_config(self) -> Optional[StartupPeriodConfig]:
        """
        Récupère la configuration de la période de démarrage
        
        Returns:
            Configuration ou None si pas trouvée
        """
        return self.db.query(StartupPeriodConfig).first()
    
    def get_buffer_breakdown(self, service: Service) -> dict:
        """
        Retourne un détail du calcul des buffers
        
        Args:
            service: Le service
            
        Returns:
            Dictionnaire avec le détail des buffers
        """
        startup_buffer = self.calculate_startup_buffer(service)
        base_duration = service.duration_minutes
        effective_duration = base_duration + startup_buffer
        
        return {
            "service_name": service.name,
            "base_duration_minutes": base_duration,
            "startup_buffer_minutes": startup_buffer,
            "effective_duration_minutes": effective_duration,
            "startup_period_active": self.is_startup_period_active(),
            "target_duration_minutes": self.STARTUP_TARGET_DURATION_MINUTES
        }
    
    def apply_startup_buffers_to_service(self, service: Service) -> Service:
        """
        Applique temporairement les buffers de démarrage aux champs buffer du service
        (pour compatibilité avec le système existant)
        
        Args:
            service: Le service à modifier
            
        Returns:
            Service avec buffers appliqués
        """
        if not self.is_startup_period_active():
            return service
        
        startup_buffer = self.calculate_startup_buffer(service)
        
        # Répartir le buffer entre before et after (plus de buffer after pour le nettoyage)
        buffer_before = startup_buffer // 3  # 1/3 avant
        buffer_after = startup_buffer - buffer_before  # 2/3 après
        
        # Créer une copie du service avec les nouveaux buffers
        service.buffer_before_minutes = buffer_before
        service.buffer_after_minutes = buffer_after
        
        return service
