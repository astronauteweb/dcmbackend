from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
from datetime import datetime


class PractitionerUser(Base):
    """
    Modèle pour les utilisateurs praticiens du back office.
    Lié au modèle Practitioner existant pour l'authentification.
    """
    __tablename__ = "practitioner_users"
    
    id = Column(Integer, primary_key=True, index=True)
    practitioner_id = Column(Integer, ForeignKey("practitioners.id"), nullable=False, unique=True)
    email = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_login = Column(DateTime, nullable=True)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relations
    practitioner = relationship("Practitioner", back_populates="user_account")
    auth_sessions = relationship("AuthSession", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<PractitionerUser(id={self.id}, email='{self.email}', practitioner_id={self.practitioner_id})>"


class AuthSession(Base):
    """
    Modèle pour gérer les sessions d'authentification JWT.
    Permet la révocation et le suivi des tokens actifs.
    """
    __tablename__ = "auth_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("practitioner_users.id"), nullable=False)
    token_hash = Column(String, nullable=False, unique=True, index=True)
    refresh_token_hash = Column(String, nullable=True, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False)
    refresh_expires_at = Column(DateTime, nullable=True)
    is_revoked = Column(Boolean, default=False, nullable=False)
    user_agent = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    last_used_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relations
    user = relationship("PractitionerUser", back_populates="auth_sessions")
    
    def __repr__(self):
        return f"<AuthSession(id={self.id}, user_id={self.user_id}, expires_at={self.expires_at})>"


class AuditLog(Base):
    """
    Modèle pour l'audit des actions sensibles dans le back office.
    Traçabilité complète des actions des praticiens.
    """
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("practitioner_users.id"), nullable=False)
    action = Column(String, nullable=False)  # LOGIN, LOGOUT, VIEW_BOOKING, MODIFY_BOOKING, etc.
    resource_type = Column(String, nullable=True)  # booking, practitioner, etc.
    resource_id = Column(Integer, nullable=True)
    details = Column(Text, nullable=True)  # JSON avec détails de l'action
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    success = Column(Boolean, nullable=False)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relations
    user = relationship("PractitionerUser", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, user_id={self.user_id}, action='{self.action}')>"
