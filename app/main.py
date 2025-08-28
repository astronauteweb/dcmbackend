from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import reservations

app = FastAPI(title="DouxCeMoman Backend - Réservations")

# Autoriser le front en dev (localhost:5173) à accéder à l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(reservations.router, prefix="/reservations", tags=["Réservations"])
