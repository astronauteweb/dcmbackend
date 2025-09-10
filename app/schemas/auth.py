from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class LoginRequest(BaseModel):
    """Schéma pour la requête de connexion"""
    email: EmailStr = Field(..., description="Email du praticien")
    password: str = Field(..., min_length=6, description="Mot de passe")


class LoginResponse(BaseModel):
    """Schéma pour la réponse de connexion réussie"""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Type de token")
    expires_in: int = Field(..., description="Durée de validité en secondes")
    user: "PractitionerUserResponse"


class RefreshTokenRequest(BaseModel):
    """Schéma pour le renouvellement de token"""
    refresh_token: str = Field(..., description="Refresh token")


class TokenVerificationResponse(BaseModel):
    """Schéma pour la vérification de token"""
    valid: bool = Field(..., description="Token valide ou non")
    user_id: Optional[int] = Field(None, description="ID utilisateur si token valide")
    expires_at: Optional[datetime] = Field(None, description="Date d'expiration")


class PractitionerUserResponse(BaseModel):
    """Schéma pour les données utilisateur praticien"""
    id: int
    practitioner_id: int
    email: str
    is_active: bool
    last_login: Optional[datetime]
    practitioner_name: str = Field(..., description="Nom du praticien")
    
    class Config:
        from_attributes = True


class CreatePractitionerUserRequest(BaseModel):
    """Schéma pour créer un compte praticien"""
    practitioner_id: int = Field(..., description="ID du praticien existant")
    email: EmailStr = Field(..., description="Email de connexion")
    password: str = Field(..., min_length=8, description="Mot de passe (min 8 caractères)")


class ChangePasswordRequest(BaseModel):
    """Schéma pour changer le mot de passe"""
    current_password: str = Field(..., description="Mot de passe actuel")
    new_password: str = Field(..., min_length=8, description="Nouveau mot de passe")


class AuditLogResponse(BaseModel):
    """Schéma pour les logs d'audit"""
    id: int
    action: str
    resource_type: Optional[str]
    resource_id: Optional[int]
    details: Optional[str]
    ip_address: Optional[str]
    success: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
