from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas import (
    LoginRequest, LoginResponse, RefreshTokenRequest, TokenVerificationResponse,
    PractitionerUserResponse, CreatePractitionerUserRequest, ChangePasswordRequest
)
from app.models import PractitionerUser
from app.models import Practitioner
from typing import Optional

router = APIRouter(prefix="/auth", tags=["authentication"])

security = HTTPBearer()
auth_service = AuthService()


def get_client_info(request: Request) -> tuple[str, str]:
    """Extraire les informations client de la requête"""
    user_agent = request.headers.get("user-agent", "")
    # Récupérer l'IP réelle même derrière un proxy
    ip_address = (
        request.headers.get("x-forwarded-for", "").split(",")[0].strip() or
        request.headers.get("x-real-ip", "") or
        request.client.host if request.client else ""
    )
    return user_agent, ip_address


@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Connexion d'un praticien au back office.
    
    - **email**: Email de connexion du praticien
    - **password**: Mot de passe
    
    Retourne un access token et un refresh token JWT.
    """
    user_agent, ip_address = get_client_info(request)
    
    try:
        # Authentifier l'utilisateur
        user = auth_service.authenticate_user(db, login_data.email, login_data.password)
        if not user:
            # Log de la tentative échouée
            auth_service.log_action(
                db, 0, "LOGIN_FAILED", 
                details=f"Invalid credentials for {login_data.email}",
                success=False, ip_address=ip_address, user_agent=user_agent
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Créer la session
        tokens = auth_service.create_session(db, user, user_agent, ip_address)
        
        # Préparer la réponse avec les données utilisateur
        practitioner = db.query(Practitioner).filter(Practitioner.id == user.practitioner_id).first()
        user_response = {
            "id": user.id,
            "email": user.email,
            "practitioner": {
                "id": practitioner.id if practitioner else None,
                "name": practitioner.name if practitioner else "Unknown"
            },
            "last_login": user.last_login,
            "created_at": user.created_at
        }
        
        return LoginResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type=tokens["token_type"],
            expires_in=tokens["expires_in"],
            user=user_response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        # Log de l'erreur
        auth_service.log_action(
            db, 0, "LOGIN_ERROR",
            details=f"Login error for {login_data.email}",
            success=False, error_message=str(e),
            ip_address=ip_address, user_agent=user_agent
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Déconnexion du praticien.
    Révoque le token d'accès actuel.
    """
    token = credentials.credentials
    success = auth_service.revoke_session(db, token)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    return {"message": "Successfully logged out"}


@router.get("/verify", response_model=TokenVerificationResponse)
async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Vérifier la validité d'un token d'accès.
    Utilisé par le frontend pour valider les sessions.
    """
    token = credentials.credentials
    user = auth_service.get_current_user(db, token)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    # Récupérer les informations d'expiration du token
    payload = auth_service.verify_token(token, "access")
    expires_at = None
    if payload and "exp" in payload:
        from datetime import datetime
        expires_at = datetime.fromtimestamp(payload["exp"])
    
    return TokenVerificationResponse(
        valid=True,
        user_id=user.id,
        expires_at=expires_at
    )


@router.post("/refresh", response_model=LoginResponse)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """
    Renouveler un access token avec un refresh token.
    """
    tokens = auth_service.refresh_access_token(db, refresh_data.refresh_token)
    
    if not tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Récupérer les données utilisateur pour la réponse
    payload = auth_service.verify_token(refresh_data.refresh_token, "refresh")
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    user_id = int(payload.get("sub"))
    user = db.query(PractitionerUser).filter(PractitionerUser.id == user_id).first()
    practitioner = db.query(Practitioner).filter(Practitioner.id == user.practitioner_id).first()
    
    practitioner_info = {
        "id": practitioner.id if practitioner else None,
        "name": practitioner.name if practitioner else "Unknown",
    }
    
    user_response = PractitionerUserResponse(
        id=user.id,
        email=user.email,
        practitioner=practitioner_info,
        last_login=user.last_login,
        created_at=user.created_at
    )
    
    return LoginResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        token_type=tokens["token_type"],
        expires_in=tokens["expires_in"],
        user=user_response
    )


@router.get("/profile", response_model=PractitionerUserResponse)
async def get_profile(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Récupérer le profil de l'utilisateur connecté.
    """
    token = credentials.credentials
    user = auth_service.get_current_user(db, token)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    practitioner = db.query(Practitioner).filter(Practitioner.id == user.practitioner_id).first()
    
    practitioner_info = {
        "id": practitioner.id if practitioner else None,
        "name": practitioner.name if practitioner else "Unknown",
    }

    return PractitionerUserResponse(
        id=user.id,
        email=user.email,
        practitioner=practitioner_info,
        last_login=user.last_login,
        created_at=user.created_at
    )


@router.post("/create-user")
async def create_practitioner_user(
    user_data: CreatePractitionerUserRequest,
    db: Session = Depends(get_db)
):
    """
    Créer un compte utilisateur pour un praticien.
    Endpoint d'administration - à protéger en production.
    """
    user = auth_service.create_practitioner_user(
        db, user_data.practitioner_id, user_data.email, user_data.password
    )

    practitioner = db.query(Practitioner).filter(Practitioner.id == user.practitioner_id).first()

    practitioner_info = {
        "id": practitioner.id if practitioner else None,
        "name": practitioner.name if practitioner else "Unknown",
    }

    # Return plain dict to avoid response_model validation mismatch
    return {
        "id": user.id,
        "email": user.email,
        "practitioner": practitioner_info,
        "last_login": user.last_login,
        "created_at": user.created_at,
    }


@router.post("/change-password")
async def change_password(
    password_data: ChangePasswordRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Changer le mot de passe de l'utilisateur connecté.
    """
    token = credentials.credentials
    user = auth_service.get_current_user(db, token)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    # Vérifier l'ancien mot de passe
    if not auth_service.verify_password(password_data.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    # Mettre à jour le mot de passe
    user.password_hash = auth_service.get_password_hash(password_data.new_password)
    db.commit()
    
    # Log de l'action
    auth_service.log_action(db, user.id, "PASSWORD_CHANGED", success=True)
    
    return {"message": "Password changed successfully"}


# Dependency pour récupérer l'utilisateur actuel
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> PractitionerUser:
    """
    Dependency pour récupérer l'utilisateur actuel depuis le token JWT.
    À utiliser dans les routes protégées.
    """
    token = credentials.credentials
    user = auth_service.get_current_user(db, token)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user
