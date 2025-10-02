import logging
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from sqladmin import Admin

# ==============================================================================
# CONFIGURATION DU LOGGING
# ==============================================================================
# Récupérer le logger racine
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO) # Définir le niveau de log

# Créer un handler pour la sortie standard (console)
stream_handler = logging.StreamHandler(sys.stdout)

# Créer un formateur pour les messages de log
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
stream_handler.setFormatter(formatter)

# Ajouter le handler au logger racine (s'il n'y en a pas déjà un)
if not root_logger.handlers:
    root_logger.addHandler(stream_handler)

# ==============================================================================
from app.routers import bookings, availability, services, questionnaires, daily_limits, rooms, admin, auth, backoffice, gift_vouchers, payments, notifications, notifications_sse
from app.core.database import engine
from app.core.config import settings
from app.admin_views import (
    ServiceAdmin,
    ServiceCategoryAdmin,
    PractitionerAdmin,
    RoomAdmin,
    BookingAdmin,
    GiftVoucherAdmin,
)
from app.admin_auth import AdminAuth

app = FastAPI(
    title="DouxCeMoman Backend - Système de Réservation",
    root_path="/api"
)

# Autoriser le front en dev (localhost:5173) à accéder à l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://douxcemoman.fr"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Sessions (nécessaire pour l'authentification SQLAdmin)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    session_cookie="admin_session",
)

app.include_router(bookings.router)
app.include_router(availability.router)
app.include_router(services.router)
app.include_router(questionnaires.router)
app.include_router(daily_limits.router)
app.include_router(rooms.router)
app.include_router(admin.router)
app.include_router(auth.router)
app.include_router(backoffice.router)
app.include_router(gift_vouchers.router)
app.include_router(payments.router)
app.include_router(notifications.router)
app.include_router(notifications_sse.router)

# ==============================================================================
# SQLAdmin - Interface d'administration
# Montée sous /api/_admin pour éviter le conflit avec les routes /api/admin
# ==============================================================================
admin_ui = Admin(
    app,
    engine,
    base_url="/_admin",
    authentication_backend=AdminAuth(secret_key=settings.secret_key),
)
admin_ui.add_view(ServiceAdmin)
admin_ui.add_view(ServiceCategoryAdmin)
admin_ui.add_view(PractitionerAdmin)
admin_ui.add_view(RoomAdmin)
admin_ui.add_view(BookingAdmin)
admin_ui.add_view(GiftVoucherAdmin)
