"""Integrations (BYOI) API endpoints."""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.integration import Integration

router = APIRouter()

SUPPORTED_PROVIDERS = {
    "storage": ["aws_s3", "gcs", "azure_blob"],
    "database": ["postgresql", "mysql", "mongodb"],
    "vector": ["pinecone", "weaviate", "milvus", "chroma", "faiss"],
}


class IntegrationCreate(BaseModel):
    name: str
    provider: str
    config: dict = {}  # Non-sensitive config (bucket name, region, etc.)
    credentials: dict = {}  # Will be encrypted - API keys, connection strings


class IntegrationResponse(BaseModel):
    id: str
    name: str
    provider: str
    is_active: bool
    config: dict
    created_at: str

    class Config:
        from_attributes = True


def validate_provider(provider: str) -> bool:
    """Check if provider is supported."""
    for providers in SUPPORTED_PROVIDERS.values():
        if provider in providers:
            return True
    return False


@router.post("/", response_model=IntegrationResponse)
async def create_integration(
    data: IntegrationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Connect a new integration (BYOI)."""
    if not validate_provider(data.provider):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported provider. Supported: {SUPPORTED_PROVIDERS}",
        )

    # TODO: Encrypt credentials using app.services.integrations.encryption
    integration = Integration(
        user_id=uuid.UUID(current_user["sub"]),
        name=data.name,
        provider=data.provider,
        config={**data.config, "has_credentials": bool(data.credentials)},
    )
    db.add(integration)
    await db.commit()
    await db.refresh(integration)

    return IntegrationResponse(
        id=str(integration.id),
        name=integration.name,
        provider=integration.provider,
        is_active=integration.is_active,
        config=integration.config or {},
        created_at=integration.created_at.isoformat() if integration.created_at else "",
    )


@router.get("/", response_model=list[IntegrationResponse])
async def list_integrations(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List user's integrations."""
    result = await db.execute(
        select(Integration).where(Integration.user_id == uuid.UUID(current_user["sub"]))
    )
    integrations = result.scalars().all()

    return [
        IntegrationResponse(
            id=str(i.id),
            name=i.name,
            provider=i.provider,
            is_active=i.is_active,
            config=i.config or {},
            created_at=i.created_at.isoformat() if i.created_at else "",
        )
        for i in integrations
    ]


@router.get("/providers")
async def get_supported_providers():
    """Get list of supported BYOI providers."""
    return SUPPORTED_PROVIDERS
