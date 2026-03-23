"""Dataset API endpoints."""
import uuid
import io
import csv
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.dataset import Dataset, Document, DocumentChunk, DocumentStatus
from app.models.user import WorkspaceMember
from app.services.vectorstore import get_vector_store

router = APIRouter()


class DatasetCreate(BaseModel):
    workspace_id: str
    name: str
    description: str | None = None
    chunk_size: int = 512
    chunk_overlap: int = 50
    chunking_strategy: str = "recursive"
    embedding_model: str = "text-embedding-3-small"


class DatasetResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: str | None
    chunk_size: int
    chunk_overlap: int
    chunking_strategy: str
    document_count: int = 0
    chunk_count: int = 0

    class Config:
        from_attributes = True


async def verify_workspace_access(db: AsyncSession, user_id: str, workspace_id: str):
    """Verify user has access to workspace."""
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == uuid.UUID(workspace_id),
            WorkspaceMember.user_id == uuid.UUID(user_id),
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")


@router.post("/", response_model=DatasetResponse)
async def create_dataset(
    data: DatasetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new dataset."""
    await verify_workspace_access(db, current_user["sub"], data.workspace_id)

    dataset = Dataset(
        workspace_id=uuid.UUID(data.workspace_id),
        name=data.name,
        description=data.description,
        chunk_size=data.chunk_size,
        chunk_overlap=data.chunk_overlap,
        chunking_strategy=data.chunking_strategy,
        embedding_model=data.embedding_model,
    )
    db.add(dataset)
    await db.flush()
    dataset.vector_namespace = f"ds_{dataset.id}"
    from app.models.acl import DatasetPermission, DatasetRole
    owner_perm = DatasetPermission(dataset_id=dataset.id, user_id=uuid.UUID(current_user["sub"]), role=DatasetRole.OWNER)
    db.add(owner_perm)
    await db.commit()
    await db.refresh(dataset)

    return DatasetResponse(
        id=str(dataset.id),
        workspace_id=str(dataset.workspace_id),
        name=dataset.name,
        description=dataset.description,
        chunk_size=dataset.chunk_size,
        chunk_overlap=dataset.chunk_overlap,
        chunking_strategy=dataset.chunking_strategy,
    )


@router.get("/", response_model=list[DatasetResponse])
async def list_datasets(
    workspace_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List datasets in a workspace."""
    await verify_workspace_access(db, current_user["sub"], workspace_id)

    result = await db.execute(
        select(Dataset)
        .where(Dataset.workspace_id == uuid.UUID(workspace_id))
        .order_by(Dataset.created_at.desc())
    )
    datasets = result.scalars().all()

    response = []
    for ds in datasets:
        doc_count = await db.scalar(
            select(func.count()).select_from(Document).where(Document.dataset_id == ds.id)
        )
        chunk_count = await db.scalar(
            select(func.count())
            .select_from(DocumentChunk)
            .join(Document)
            .where(Document.dataset_id == ds.id)
        )
        response.append(
            DatasetResponse(
                id=str(ds.id),
                workspace_id=str(ds.workspace_id),
                name=ds.name,
                description=ds.description,
                chunk_size=ds.chunk_size,
                chunk_overlap=ds.chunk_overlap,
                chunking_strategy=ds.chunking_strategy,
                document_count=doc_count or 0,
                chunk_count=chunk_count or 0,
            )
        )
    return response


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get dataset by ID."""
    result = await db.execute(select(Dataset).where(Dataset.id == uuid.UUID(dataset_id)))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    await verify_workspace_access(db, current_user["sub"], str(dataset.workspace_id))

    doc_count = await db.scalar(
        select(func.count()).select_from(Document).where(Document.dataset_id == dataset.id)
    )

    return DatasetResponse(
        id=str(dataset.id),
        workspace_id=str(dataset.workspace_id),
        name=dataset.name,
        description=dataset.description,
        chunk_size=dataset.chunk_size,
        chunk_overlap=dataset.chunk_overlap,
        chunking_strategy=dataset.chunking_strategy,
        document_count=doc_count or 0,
        chunk_count=0,
    )


@router.get("/{dataset_id}/export")
async def export_dataset(
    dataset_id: str,
    format: str = Query("csv", regex="^(csv|jsonl)$"),
    include_embeddings: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Export dataset chunks (and optional embeddings).
    - format: csv or jsonl
    - include_embeddings: include vector embeddings if available
    """
    result = await db.execute(select(Dataset).where(Dataset.id == uuid.UUID(dataset_id)))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    await verify_workspace_access(db, current_user["sub"], str(dataset.workspace_id))

    # fetch documents and chunks
    chunk_result = await db.execute(
        select(DocumentChunk, Document)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(Document.dataset_id == dataset.id)
        .order_by(Document.created_at, DocumentChunk.chunk_index)
    )
    rows = chunk_result.all()

    embeddings_map = {}
    if include_embeddings:
        vector_ids = [c.vector_id for c, _ in rows if c.vector_id]
        store = get_vector_store(dataset.vector_namespace or f"ds_{dataset.id}")
        embeddings_map = await store.get_embeddings(vector_ids) if vector_ids else {}

    export_detail = {
        "format": format,
        "include_embeddings": include_embeddings,
        "rows": len(rows),
    }
    from app.services.audit import log_action
    from app.models.audit import AuditAction
    await log_action(
        db,
        action=AuditAction.EXPORT,
        user_id=current_user["sub"],
        workspace_id=str(dataset.workspace_id),
        dataset_id=str(dataset.id),
        target_type="dataset",
        target_id=str(dataset.id),
        detail=export_detail,
    )

    if format == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "document_id",
                "filename",
                "chunk_index",
                "page_number",
                "start_char",
                "end_char",
                "content",
                "vector_id",
                "embedding",
            ]
        )
        for chunk, doc in rows:
            writer.writerow(
                [
                    str(doc.id),
                    doc.filename,
                    chunk.chunk_index,
                    chunk.page_number,
                    chunk.start_char,
                    chunk.end_char,
                    chunk.content or "",
                    chunk.vector_id,
                    json.dumps(embeddings_map.get(chunk.vector_id)) if include_embeddings else "",
                ]
            )
        buffer.seek(0)
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="dataset_{dataset_id}.csv"'},
        )

    # jsonl
    def generate_jsonl():
        for chunk, doc in rows:
            yield json.dumps(
                {
                    "document_id": str(doc.id),
                    "filename": doc.filename,
                    "chunk_index": chunk.chunk_index,
                    "page_number": chunk.page_number,
                    "start_char": chunk.start_char,
                    "end_char": chunk.end_char,
                    "content": chunk.content,
                    "vector_id": chunk.vector_id,
                    "embedding": embeddings_map.get(chunk.vector_id) if include_embeddings else None,
                }
            ) + "\n"

    return StreamingResponse(
        generate_jsonl(),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f'attachment; filename="dataset_{dataset_id}.jsonl"'},
    )
