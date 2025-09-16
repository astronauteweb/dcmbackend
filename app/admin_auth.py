from typing import Optional

from fastapi import Request
from sqladmin.authentication import AuthenticationBackend

from app.core.database import SessionLocal
from app.core.config import settings
from app.services.auth_service import AuthService


class AdminAuth(AuthenticationBackend):
    """SQLAdmin authentication backend using existing PractitionerUser accounts.

    Stores the access token in the Starlette session under 'admin_token'.
    """

    def __init__(self, secret_key: str, login_path: str = "/_admin/login") -> None:
        # SQLAdmin AuthenticationBackend requires a secret_key for signing session data
        super().__init__(secret_key=secret_key)
        self.auth_service = AuthService()
        self.login_path = login_path

    async def login(self, request: Request) -> bool:
        form = await request.form()
        email: str = form.get("username") or form.get("email") or ""
        password: str = form.get("password") or ""

        # Authenticate against PractitionerUser
        db = SessionLocal()
        try:
            user = self.auth_service.authenticate_user(db, email=email, password=password)
            if not user:
                return False

            # Access control: if ADMIN_EMAILS configured, allow if email in list OR user.is_admin
            # If not configured, require user.is_admin
            if settings.admin_emails:
                if (user.email.lower() not in settings.admin_emails) and (not getattr(user, "is_admin", False)):
                    return False
            else:
                if not getattr(user, "is_admin", False):
                    return False

            # Create a session with tokens
            session_data = self.auth_service.create_session(
                db,
                user=user,
                user_agent=request.headers.get("user-agent"),
                ip_address=request.client.host if request.client else None,
            )
            # Persist access token in server-side session
            request.session["admin_token"] = session_data["access_token"]
            request.session["admin_user_id"] = user.id
            return True
        finally:
            db.close()

    async def logout(self, request: Request) -> bool:
        token: Optional[str] = request.session.get("admin_token")
        if token:
            db = SessionLocal()
            try:
                self.auth_service.revoke_session(db, token)
            finally:
                db.close()
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        token: Optional[str] = request.session.get("admin_token")
        if not token:
            return False
        db = SessionLocal()
        try:
            user = self.auth_service.get_current_user(db, token)
            if not user:
                return False
            # Enforce allowed emails / is_admin at each request as well
            if settings.admin_emails:
                if (user.email.lower() not in settings.admin_emails) and (not getattr(user, "is_admin", False)):
                    return False
            else:
                if not getattr(user, "is_admin", False):
                    return False
            return True
        finally:
            db.close()
