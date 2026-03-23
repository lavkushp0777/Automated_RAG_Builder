"""API router aggregation."""
from fastapi import APIRouter
from app.api import auth, workspaces, datasets, documents, integrations, chat, health, websocket, settings, audit

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
router.include_router(settings.router, prefix="/settings", tags=["Settings"])
router.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])
router.include_router(workspaces.router, prefix="/workspaces", tags=["Workspaces"])
router.include_router(datasets.router, prefix="/datasets", tags=["Datasets"])
router.include_router(documents.router, prefix="/documents", tags=["Documents"])
router.include_router(integrations.router, prefix="/integrations", tags=["Integrations"])
router.include_router(chat.router, prefix="/chat", tags=["Chat"])
router.include_router(health.router, prefix="/health", tags=["Health"])
router.include_router(audit.router, prefix="/audit", tags=["Audit"])
