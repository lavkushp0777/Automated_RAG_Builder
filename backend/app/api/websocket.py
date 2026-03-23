"""WebSocket endpoints for real-time ingestion status and notifications."""
import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from typing import Dict, Set
from app.core.security import get_current_user_optional

router = APIRouter()

# In-memory: document_id -> status (for broadcast)
# Production: use Redis pub/sub
ingestion_status: Dict[str, dict] = {}
document_subscribers: Dict[str, Set[WebSocket]] = {}  # dataset_id -> websockets
active_connections: Set[WebSocket] = set()


async def broadcast_ingestion_status(dataset_id: str, document_id: str, status: str, progress: int = 0, error: str = None):
    """Broadcast ingestion status to all subscribers of this dataset."""
    payload = {
        "type": "ingestion_status",
        "document_id": document_id,
        "dataset_id": dataset_id,
        "status": status,
        "progress": progress,
        "error": error,
    }
    ingestion_status[document_id] = payload

    subscribers = document_subscribers.get(dataset_id, set()) | active_connections
    dead = set()
    for ws in subscribers:
        try:
            await ws.send_json(payload)
        except Exception:
            dead.add(ws)
    for ws in dead:
        subscribers.discard(ws)
        if ws in active_connections:
            active_connections.discard(ws)


@router.websocket("/ingestion")
async def websocket_ingestion(websocket: WebSocket):
    """WebSocket for real-time ingestion progress. Send { dataset_id } to subscribe."""
    await websocket.accept()
    active_connections.add(websocket)
    subscribed_dataset: str | None = None

    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("action") == "subscribe" and msg.get("dataset_id"):
                    subscribed_dataset = msg["dataset_id"]
                    if subscribed_dataset not in document_subscribers:
                        document_subscribers[subscribed_dataset] = set()
                    document_subscribers[subscribed_dataset].add(websocket)
                    await websocket.send_json({
                        "type": "subscribed",
                        "dataset_id": subscribed_dataset,
                    })
                elif msg.get("action") == "unsubscribe":
                    if subscribed_dataset and subscribed_dataset in document_subscribers:
                        document_subscribers[subscribed_dataset].discard(websocket)
                    subscribed_dataset = None
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        pass
    finally:
        active_connections.discard(websocket)
        if subscribed_dataset and subscribed_dataset in document_subscribers:
            document_subscribers[subscribed_dataset].discard(websocket)


@router.get("/ingestion/status/{document_id}")
async def get_ingestion_status(document_id: str):
    """Get current ingestion status for a document (for polling fallback)."""
    return ingestion_status.get(document_id, {"status": "unknown", "document_id": document_id})
