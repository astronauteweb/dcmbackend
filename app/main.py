from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import bookings, availability, services, questionnaires, daily_limits, rooms, admin, auth, backoffice

app = FastAPI(
    title="DouxCeMoman Backend - Système de Réservation",
    root_path="/api"
)

# Autoriser le front en dev (localhost:5173) à accéder à l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://douxcemoman.fr"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
