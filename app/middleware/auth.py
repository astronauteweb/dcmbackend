from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
import jwt
from datetime import datetime

from app.core.config import settings
from app.core.database import get_db
from app.models import PractitionerUser, AuthSession
from app.services.auth_service import AuthService


class AuthMiddleware:
    """
    Middleware d'authentification pour protéger les routes du back office.
    Vérifie la validité des tokens JWT et l'état des sessions.
    """
    
    def __init__(self):
        self.auth_service = AuthService()
        self.security = HTTPBearer(auto_error=False)
    
    async def __call__(self, request: Request, call_next):
        """
        Middleware principal qui vérifie l'authentification pour les routes protégées.
        """
        # Vérifier si la route nécessite une authentification
        if not self._requires_auth(request.url.path):
            return await call_next(request)
        
        # Extraire le token de l'en-tête Authorization
        try:
            credentials = await self.security(request)
            if not credentials:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Missing authentication token",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            token = credentials.credentials
            
            # Valider le token et récupérer l'utilisateur
            db = next(get_db())
            try:
                user = await self._validate_token(db, token, request)
                if not user:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid or expired token",
                        headers={"WWW-Authenticate": "Bearer"},
                    )
                
                # Ajouter l'utilisateur à la requête pour les endpoints
                request.state.current_user = user
                
                # Continuer vers l'endpoint
                response = await call_next(request)
                
                # Mettre à jour la dernière utilisation de la session
                await self._update_session_last_used(db, token)
                
                return response
                
            finally:
                db.close()
                
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Authentication error"
            )
    
    def _requires_auth(self, path: str) -> bool:
        """
        Détermine si une route nécessite une authentification.
        """
        # Routes publiques (pas d'authentification requise)
        public_routes = [
            "/api/auth/login",
            "/api/auth/refresh",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/services",
            "/api/bookings",
            "/api/slots",
            "/api/questionnaires",
            "/api/daily-limits",
            "/api/rooms"
        ]
        
        # Vérifier les routes publiques exactes
        if path in public_routes:
            return False
        
        # Vérifier les préfixes publics
        public_prefixes = [
            "/api/auth/",
            "/static/",
            "/favicon.ico"
        ]
        
        for prefix in public_prefixes:
            if path.startswith(prefix):
                return False
        
        # Routes protégées (authentification requise)
        protected_prefixes = [
            "/api/backoffice/",
            "/api/auth/logout",
            "/api/auth/verify",
            "/api/auth/profile",
            "/api/auth/change-password"
        ]
        
        for prefix in protected_prefixes:
            if path.startswith(prefix):
                return True
        
        # Par défaut, pas d'authentification requise
        return False
    
    async def _validate_token(self, db: Session, token: str, request: Request) -> Optional[PractitionerUser]:
        """
        Valide un token JWT et retourne l'utilisateur associé.
        """
        try:
            # Décoder le token JWT
            payload = jwt.decode(
                token, 
                settings.JWT_SECRET_KEY, 
                algorithms=[settings.JWT_ALGORITHM]
            )
            
            user_id = payload.get("sub")
            if not user_id:
                return None
            
            # Vérifier l'expiration
            exp = payload.get("exp")
            if not exp or datetime.utcnow().timestamp() > exp:
                return None
            
            # Récupérer l'utilisateur
            user = db.query(PractitionerUser).filter(
                PractitionerUser.id == int(user_id),
                PractitionerUser.is_active == True
            ).first()
            
            if not user:
                return None
            
            # Vérifier que la session existe et n'est pas révoquée
            token_hash = self.auth_service._hash_token(token)
            session = db.query(AuthSession).filter(
                AuthSession.user_id == user.id,
                AuthSession.token_hash == token_hash,
                AuthSession.is_revoked == False,
                AuthSession.expires_at > datetime.utcnow()
            ).first()
            
            if not session:
                return None
            
            # Vérifier si l'utilisateur est verrouillé
            if user.locked_until and user.locked_until > datetime.utcnow():
                return None
            
            return user
            
        except jwt.InvalidTokenError:
            return None
        except Exception:
            return None
    
    async def _update_session_last_used(self, db: Session, token: str):
        """
        Met à jour la dernière utilisation de la session.
        """
        try:
            token_hash = self.auth_service._hash_token(token)
            session = db.query(AuthSession).filter(
                AuthSession.token_hash == token_hash
            ).first()
            
            if session:
                session.last_used_at = datetime.utcnow()
                db.commit()
                
        except Exception:
            # Ignorer les erreurs de mise à jour de session
            pass


# Fonction utilitaire pour obtenir l'utilisateur actuel dans les endpoints
def get_current_user_from_request(request: Request) -> PractitionerUser:
    """
    Récupère l'utilisateur actuel depuis la requête.
    À utiliser dans les endpoints protégés.
    """
    if not hasattr(request.state, 'current_user'):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    
    return request.state.current_user


# Middleware de protection des routes spécifiques
class BackofficeAuthMiddleware:
    """
    Middleware spécialisé pour les routes du back office.
    Ajoute des vérifications supplémentaires et des logs d'audit.
    """
    
    def __init__(self):
        self.auth_service = AuthService()
    
    async def __call__(self, request: Request, call_next):
        """
        Middleware pour les routes /api/backoffice/*
        """
        # Vérifier que l'utilisateur est authentifié
        if not hasattr(request.state, 'current_user'):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required for backoffice access"
            )
        
        user = request.state.current_user
        
        # Vérifications supplémentaires pour le back office
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated"
            )
        
        # Log de l'accès au back office
        db = next(get_db())
        try:
            self.auth_service.log_action(
                db, user.id, "BACKOFFICE_ACCESS",
                details=f"Accessed {request.method} {request.url.path}",
                success=True
            )
        except Exception:
            # Ne pas bloquer la requête si le log échoue
            pass
        finally:
            db.close()
        
        # Continuer vers l'endpoint
        return await call_next(request)


# Décorateur pour protéger des fonctions spécifiques
def require_auth(func):
    """
    Décorateur pour protéger des fonctions individuelles.
    """
    async def wrapper(*args, **kwargs):
        # Récupérer la requête depuis les arguments
        request = None
        for arg in args:
            if isinstance(arg, Request):
                request = arg
                break
        
        if not request:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Request object not found"
            )
        
        # Vérifier l'authentification
        if not hasattr(request.state, 'current_user'):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required"
            )
        
        return await func(*args, **kwargs)
    
    return wrapper


# Décorateur pour vérifier les permissions spécifiques
def require_permission(permission: str):
    """
    Décorateur pour vérifier des permissions spécifiques.
    Pour l'instant, tous les praticiens authentifiés ont les mêmes permissions.
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Pour l'instant, tous les praticiens authentifiés ont accès
            # Cette fonction peut être étendue pour gérer des rôles spécifiques
            return await func(*args, **kwargs)
        return wrapper
    return decorator
