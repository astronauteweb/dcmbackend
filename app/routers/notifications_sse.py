"""
Server-Sent Events (SSE) pour les notifications en temps réel

Ce module permet d'envoyer des notifications en temps réel au frontend
via SSE (Server-Sent Events).
"""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.notification_service import NotificationService
import asyncio
import json
from typing import AsyncGenerator

router = APIRouter(prefix="/backoffice/notifications", tags=["notifications-sse"])

# Stockage des clients connectés
connected_clients = set()


async def event_generator(db: Session) -> AsyncGenerator[str, None]:
    """
    Générateur d'événements SSE pour les notifications
    
    Envoie le compteur de notifications non lues toutes les 5 secondes
    """
    try:
        # Ajouter ce client à la liste des connectés
        client_id = id(db)
        connected_clients.add(client_id)
        
        # Envoyer un message de connexion
        yield f"data: {json.dumps({'type': 'connected', 'message': 'SSE connected'})}\n\n"
        
        last_count = -1
        
        while True:
            try:
                # Récupérer le compteur actuel
                current_count = NotificationService.get_unread_count(db)
                
                # Envoyer seulement si le compteur a changé
                if current_count != last_count:
                    data = {
                        'type': 'unread_count',
                        'count': current_count
                    }
                    yield f"data: {json.dumps(data)}\n\n"
                    last_count = current_count
                
                # Heartbeat pour maintenir la connexion
                yield f": heartbeat\n\n"
                
                # Attendre 5 secondes avant la prochaine vérification
                await asyncio.sleep(5)
                
            except Exception as e:
                print(f"Erreur dans event_generator: {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
                await asyncio.sleep(5)
                
    except asyncio.CancelledError:
        # Client déconnecté
        if client_id in connected_clients:
            connected_clients.remove(client_id)
        raise
    finally:
        # Nettoyage
        if client_id in connected_clients:
            connected_clients.remove(client_id)


@router.get("/stream")
async def notification_stream(db: Session = Depends(get_db)):
    """
    Endpoint SSE pour recevoir les notifications en temps réel
    
    Le client se connecte à cet endpoint et reçoit des mises à jour
    automatiques du compteur de notifications non lues.
    
    Format des messages:
    - type: 'connected' - Connexion établie
    - type: 'unread_count' - Mise à jour du compteur (count: number)
    - type: 'error' - Erreur survenue
    """
    return StreamingResponse(
        event_generator(db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Désactiver le buffering nginx
        }
    )


@router.get("/stream/status")
async def stream_status():
    """
    Obtenir le statut du stream SSE
    
    Retourne le nombre de clients connectés
    """
    return {
        "connected_clients": len(connected_clients),
        "status": "active" if connected_clients else "idle"
    }
