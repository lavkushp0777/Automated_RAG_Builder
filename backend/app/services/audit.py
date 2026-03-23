from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit import AuditLog, AuditAction
import uuid


async def log_action(
    db: AsyncSession,
    *,
    action: AuditAction,
    user_id: Optional[str],
    workspace_id: Optional[str] = None,
    dataset_id: Optional[str] = None,
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    detail: Optional[Dict[str, Any]] = None,
):
    """Persist an audit log entry (best-effort)."""
    try:
        entry = AuditLog(
            user_id=uuid.UUID(user_id) if user_id else None,
            workspace_id=uuid.UUID(workspace_id) if workspace_id else None,
            dataset_id=uuid.UUID(dataset_id) if dataset_id else None,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail or {},
        )
        db.add(entry)
        await db.commit()
    except Exception:
        # Do not break primary flow on audit failure.
        await db.rollback()
        return
