from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from app.models import PractitionerUser, AuthSession, AuditLog
from app.models import Practitioner
import secrets
import hashlib
from app.core.config import settings


class AuthService:
    """Service d'authentification pour les praticiens"""
    
    def __init__(self):
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.SECRET_KEY = getattr(settings, 'secret_key', 'your-secret-key-change-in-production')
        self.ALGORITHM = settings.algorithm
        self.ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
        self.REFRESH_TOKEN_EXPIRE_DAYS = settings.refresh_token_expire_days
        self.MAX_FAILED_ATTEMPTS = 5
        self.LOCKOUT_DURATION_MINUTES = 15

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Vérifier un mot de passe"""
        return self.pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        """Hasher un mot de passe"""
        return self.pwd_context.hash(password)

    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Créer un JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        return encoded_jwt

    def create_refresh_token(self, data: Dict[str, Any]) -> str:
        """Créer un JWT refresh token"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        return encoded_jwt

    def verify_token(self, token: str, token_type: str = "access") -> Optional[Dict[str, Any]]:
        """Vérifier et décoder un JWT token"""
        try:
            payload = jwt.decode(token, self.SECRET_KEY, algorithms=[self.ALGORITHM])
            if payload.get("type") != token_type:
                return None
            return payload
        except JWTError:
            return None

    def hash_token(self, token: str) -> str:
        """Hasher un token pour le stockage en base"""
        return hashlib.sha256(token.encode()).hexdigest()

    def is_user_locked(self, user: PractitionerUser) -> bool:
        """Vérifier si un utilisateur est verrouillé"""
        if user.locked_until and user.locked_until > datetime.utcnow():
            return True
        return False

    def lock_user(self, db: Session, user: PractitionerUser):
        """Verrouiller un utilisateur après trop de tentatives échouées"""
        user.locked_until = datetime.utcnow() + timedelta(minutes=self.LOCKOUT_DURATION_MINUTES)
        db.commit()

    def reset_failed_attempts(self, db: Session, user: PractitionerUser):
        """Réinitialiser les tentatives échouées"""
        user.failed_login_attempts = 0
        user.locked_until = None
        db.commit()

    def increment_failed_attempts(self, db: Session, user: PractitionerUser):
        """Incrémenter les tentatives échouées"""
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= self.MAX_FAILED_ATTEMPTS:
            self.lock_user(db, user)
        db.commit()

    def authenticate_user(self, db: Session, email: str, password: str) -> Optional[PractitionerUser]:
        """Authentifier un utilisateur"""
        user = db.query(PractitionerUser).filter(PractitionerUser.email == email).first()
        if not user:
            return None
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is inactive"
            )
        
        if self.is_user_locked(user):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed attempts. Account is temporarily locked."
            )
        
        if not self.verify_password(password, user.password_hash):
            self.increment_failed_attempts(db, user)
            return None
        
        # Réinitialiser les tentatives échouées en cas de succès
        if user.failed_login_attempts > 0:
            self.reset_failed_attempts(db, user)
        
        return user

    def create_session(self, db: Session, user: PractitionerUser, user_agent: str = None, ip_address: str = None) -> Dict[str, Any]:
        """Créer une session d'authentification"""
        # Créer les tokens
        access_token = self.create_access_token(data={"sub": str(user.id)})
        refresh_token = self.create_refresh_token(data={"sub": str(user.id)})
        
        # Hasher les tokens pour le stockage
        access_token_hash = self.hash_token(access_token)
        refresh_token_hash = self.hash_token(refresh_token)
        
        # Créer la session en base
        session = AuthSession(
            user_id=user.id,
            token_hash=access_token_hash,
            refresh_token_hash=refresh_token_hash,
            expires_at=datetime.utcnow() + timedelta(minutes=self.ACCESS_TOKEN_EXPIRE_MINUTES),
            refresh_expires_at=datetime.utcnow() + timedelta(days=self.REFRESH_TOKEN_EXPIRE_DAYS),
            user_agent=user_agent,
            ip_address=ip_address
        )
        
        db.add(session)
        
        # Mettre à jour la dernière connexion
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Log de l'action
        self.log_action(db, user.id, "LOGIN", success=True, ip_address=ip_address, user_agent=user_agent)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": self.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }

    def revoke_session(self, db: Session, token: str) -> bool:
        """Révoquer une session"""
        token_hash = self.hash_token(token)
        session = db.query(AuthSession).filter(
            AuthSession.token_hash == token_hash,
            AuthSession.is_revoked == False
        ).first()
        
        if session:
            session.is_revoked = True
            db.commit()
            
            # Log de l'action
            self.log_action(db, session.user_id, "LOGOUT", success=True)
            return True
        
        return False

    def refresh_access_token(self, db: Session, refresh_token: str) -> Optional[Dict[str, Any]]:
        """Renouveler un access token"""
        payload = self.verify_token(refresh_token, "refresh")
        if not payload:
            return None
        
        user_id = int(payload.get("sub"))
        refresh_token_hash = self.hash_token(refresh_token)
        
        # Vérifier que le refresh token existe et n'est pas révoqué
        session = db.query(AuthSession).filter(
            AuthSession.refresh_token_hash == refresh_token_hash,
            AuthSession.user_id == user_id,
            AuthSession.is_revoked == False,
            AuthSession.refresh_expires_at > datetime.utcnow()
        ).first()
        
        if not session:
            return None
        
        # Créer un nouveau access token
        user = db.query(PractitionerUser).filter(PractitionerUser.id == user_id).first()
        if not user or not user.is_active:
            return None
        
        new_access_token = self.create_access_token(data={"sub": str(user_id)})
        new_refresh_token = self.create_refresh_token(data={"sub": str(user_id)})
        
        # Mettre à jour la session
        session.token_hash = self.hash_token(new_access_token)
        session.refresh_token_hash = self.hash_token(new_refresh_token)
        session.expires_at = datetime.utcnow() + timedelta(minutes=self.ACCESS_TOKEN_EXPIRE_MINUTES)
        session.refresh_expires_at = datetime.utcnow() + timedelta(days=self.REFRESH_TOKEN_EXPIRE_DAYS)
        session.last_used_at = datetime.utcnow()
        
        db.commit()
        
        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "expires_in": self.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }

    def get_current_user(self, db: Session, token: str) -> Optional[PractitionerUser]:
        """Récupérer l'utilisateur actuel depuis un token"""
        payload = self.verify_token(token, "access")
        if not payload:
            return None
        
        user_id = int(payload.get("sub"))
        token_hash = self.hash_token(token)
        
        # Vérifier que le token existe et n'est pas révoqué
        session = db.query(AuthSession).filter(
            AuthSession.token_hash == token_hash,
            AuthSession.user_id == user_id,
            AuthSession.is_revoked == False,
            AuthSession.expires_at > datetime.utcnow()
        ).first()
        
        if not session:
            return None
        
        # Mettre à jour la dernière utilisation
        session.last_used_at = datetime.utcnow()
        db.commit()
        
        user = db.query(PractitionerUser).filter(PractitionerUser.id == user_id).first()
        return user if user and user.is_active else None

    def log_action(self, db: Session, user_id: int, action: str, resource_type: str = None, 
                   resource_id: int = None, details: str = None, success: bool = True, 
                   error_message: str = None, ip_address: str = None, user_agent: str = None):
        """Logger une action dans l'audit"""
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            success=success,
            error_message=error_message,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        db.add(audit_log)
        db.commit()

    def create_practitioner_user(self, db: Session, practitioner_id: int, email: str, password: str) -> PractitionerUser:
        """Créer un compte utilisateur pour un praticien"""
        # Vérifier que le praticien existe
        practitioner = db.query(Practitioner).filter(Practitioner.id == practitioner_id).first()
        if not practitioner:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Practitioner not found"
            )
        
        # Vérifier que l'email n'est pas déjà utilisé
        existing_user = db.query(PractitionerUser).filter(PractitionerUser.email == email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        # Vérifier qu'un compte n'existe pas déjà pour ce praticien (relation 1-1)
        existing_by_practitioner = db.query(PractitionerUser).filter(PractitionerUser.practitioner_id == practitioner_id).first()
        if existing_by_practitioner:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Practitioner already has a user account"
            )
        
        # Créer l'utilisateur
        password_hash = self.get_password_hash(password)
        user = PractitionerUser(
            practitioner_id=practitioner_id,
            email=email,
            password_hash=password_hash,
            is_active=True
        )
        try:
            db.add(user)
            db.commit()
            db.refresh(user)
        except IntegrityError as e:
            db.rollback()
            # Retourner une erreur claire plutôt qu'un 500
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User creation failed due to unique constraint (email or practitioner already registered)"
            )
        
        return user
