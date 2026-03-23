import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.user import WorkspaceMember, WorkspaceRole
from app.models.dataset import Dataset
from app.models.acl import DatasetPermission, DatasetRole


async def require_workspace_member(db: AsyncSession, user_id: str, workspace_id: str, roles: list[WorkspaceRole] | None = None):
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == uuid.UUID(workspace_id),
            WorkspaceMember.user_id == uuid.UUID(user_id),
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    if roles and member.role not in roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    return member


async def require_dataset_access(
    db: AsyncSession,
    user_id: str,
    dataset_id: str,
    min_role: DatasetRole = DatasetRole.VIEWER,
):
    """
    Enforce dataset-level ACL; fallback to workspace membership if no explicit ACL.
    """
    dataset_result = await db.execute(select(Dataset).where(Dataset.id == uuid.UUID(dataset_id)))
    dataset = dataset_result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")

    # Dataset ACL
    acl_result = await db.execute(
        select(DatasetPermission).where(
            DatasetPermission.dataset_id == dataset.id,
            DatasetPermission.user_id == uuid.UUID(user_id),
        )
    )
    acl = acl_result.scalar_one_or_none()
    role_order = {DatasetRole.OWNER: 3, DatasetRole.EDITOR: 2, DatasetRole.VIEWER: 1}
    if acl and role_order[acl.role] >= role_order[min_role]:
        return dataset

    # Fallback: workspace member
    await require_workspace_member(db, user_id, str(dataset.workspace_id))
    return dataset
