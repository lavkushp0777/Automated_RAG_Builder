"""Workspace API endpoints."""
import uuid
from slugify import slugify
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import Workspace, WorkspaceMember, WorkspaceRole
from app.models.dataset import Dataset

router = APIRouter()


class WorkspaceCreate(BaseModel):
    name: str
    description: str | None = None
    storage_provider: str = "platform"
    vector_db_provider: str = "platform"


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None
    storage_provider: str
    vector_db_provider: str

    class Config:
        from_attributes = True


@router.post("/", response_model=WorkspaceResponse)
async def create_workspace(
    data: WorkspaceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new workspace."""
    slug = slugify(data.name) or f"workspace-{uuid.uuid4().hex[:8]}"
    workspace = Workspace(
        name=data.name,
        slug=slug,
        description=data.description,
        storage_provider=data.storage_provider,
        vector_db_provider=data.vector_db_provider,
    )
    db.add(workspace)
    await db.flush()

    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=uuid.UUID(current_user["sub"]),
        role=WorkspaceRole.OWNER,
    )
    db.add(member)
    await db.commit()
    await db.refresh(workspace)

    return WorkspaceResponse(
        id=str(workspace.id),
        name=workspace.name,
        slug=workspace.slug,
        description=workspace.description,
        storage_provider=workspace.storage_provider,
        vector_db_provider=workspace.vector_db_provider,
    )


@router.get("/", response_model=list[WorkspaceResponse])
async def list_workspaces(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List workspaces for current user."""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Workspace)
        .join(WorkspaceMember)
        .where(WorkspaceMember.user_id == uuid.UUID(current_user["sub"]))
        .options(selectinload(Workspace.datasets))
    )
    workspaces = result.scalars().all()
    return [
        WorkspaceResponse(
            id=str(w.id),
            name=w.name,
            slug=w.slug,
            description=w.description,
            storage_provider=w.storage_provider,
            vector_db_provider=w.vector_db_provider,
        )
        for w in workspaces
    ]
