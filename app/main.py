from .core.database import engine, Base
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import bookings, availability, services, questionnaires, daily_limits, rooms

#app = FastAPI(title="DouxCeMoman Backend - Système de Réservation")
# Indique à FastAPI qu'il est servi derrière /api
app = FastAPI(
    title="DouxCeMoman Backend - Système de Réservation",
    root_path="/api"
)

# Autoriser le front en dev (localhost:5173) à accéder à l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://douxcemoman.fr"],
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
