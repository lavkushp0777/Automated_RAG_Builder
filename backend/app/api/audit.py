"""Audit log endpoints."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.permissions import require_workspace_member
from app.models.audit import AuditLog
from app.models.user import WorkspaceRole

router = APIRouter()


@router.get("/")
async def list_audit_logs(
    workspace_id: str = Query(...),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    List audit events for a workspace (owner/admin only).
    """
    await require_workspace_member(db, current_user["sub"], workspace_id, roles=[WorkspaceRole.OWNER, WorkspaceRole.ADMIN])

    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.workspace_id == uuid.UUID(workspace_id))
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    )
    rows = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "action": r.action.value if hasattr(r.action, "value") else str(r.action),
            "user_id": str(r.user_id) if r.user_id else None,
            "workspace_id": str(r.workspace_id) if r.workspace_id else None,
            "dataset_id": str(r.dataset_id) if r.dataset_id else None,
            "target_type": r.target_type,
            "target_id": r.target_id,
            "detail": r.detail,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in rows
    ]
