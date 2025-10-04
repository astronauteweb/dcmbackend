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
import signal

router = APIRouter(prefix="/backoffice/notifications", tags=["notifications-sse"])

# Stockage des clients connectés
connected_clients = set()

# Flag pour arrêt gracieux
shutdown_flag = False

def signal_handler(signum, frame):
    """Gestionnaire de signal pour arrêt gracieux"""
    global shutdown_flag
    shutdown_flag = True
    print(f"Signal {signum} reçu, fermeture des connexions SSE...")


async def event_generator(db: Session) -> AsyncGenerator[str, None]:
    """
    Générateur d'événements SSE pour les notifications
    
    Envoie le compteur de notifications non lues toutes les 5 secondes
    Timeout après 1 heure d'inactivité pour libérer les ressources
    """
    try:
        # Ajouter ce client à la liste des connectés
        client_id = id(db)
        connected_clients.add(client_id)
        
        # Envoyer un message de connexion
        yield f"data: {json.dumps({'type': 'connected', 'message': 'SSE connected'})}\n\n"
        
        last_count = -1
        max_iterations = 720  # 1 heure (720 * 5 secondes)
        iteration = 0
        
        while iteration < max_iterations and not shutdown_flag:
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
                
                # Incrémenter le compteur
                iteration += 1
                
                # Attendre 5 secondes avant la prochaine vérification
                await asyncio.sleep(5)
                
            except Exception as e:
                print(f"Erreur dans event_generator: {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
                await asyncio.sleep(5)
                iteration += 1
        
        # Timeout atteint ou shutdown demandé
        if shutdown_flag:
            yield f"data: {json.dumps({'type': 'shutdown', 'message': 'Server shutting down'})}\n\n"
        else:
            yield f"data: {json.dumps({'type': 'timeout', 'message': 'Connection timeout, please reconnect'})}\n\n"
                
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
