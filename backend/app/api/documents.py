"""Document upload and ingestion API endpoints."""
import uuid
import os
import io
import csv
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, HttpUrl
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.permissions import require_dataset_access
from app.models.dataset import Dataset, Document, DocumentStatus, DocumentType, DocumentChunk
from app.models.user import WorkspaceMember
from app.services.ingestion.pipeline import ingest_document
from app.services.security.virus_scan import scan_bytes
from app.services.vectorstore import get_vector_store
from app.services.audit import log_action
from app.models.audit import AuditAction

router = APIRouter()

ALLOWED_EXTENSIONS = {
    "pdf", "docx", "doc", "xlsx", "xls", "csv", "txt", "md",
    "png", "jpg", "jpeg", "gif", "webp", "mp3", "wav", "mp4", "webm", "m4a",
}

ALLOWED_MIME = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "text/csv",
    "text/plain",
    "text/markdown",
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
    "audio/mpeg",
    "audio/wav",
    "audio/mp4",
    "video/mp4",
    "video/webm",
}


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str | None
    document_type: str
    status: str
    page_count: int | None
    error_message: str | None = None
    created_at: str

    class Config:
        from_attributes = True


async def verify_dataset_access(db: AsyncSession, user_id: str, dataset_id: str) -> Dataset:
    """Verify access and return dataset using dataset ACL or workspace membership."""
    return await require_dataset_access(db, user_id, dataset_id)


def detect_document_type(filename: str) -> DocumentType:
    """Detect document type from filename extension."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    mapping = {
        "pdf": DocumentType.PDF,
        "docx": DocumentType.DOCX, "doc": DocumentType.DOCX,
        "xlsx": DocumentType.XLSX, "xls": DocumentType.XLSX, "csv": DocumentType.CSV,
        "txt": DocumentType.TEXT, "md": DocumentType.TEXT,
        "png": DocumentType.IMAGE, "jpg": DocumentType.IMAGE, "jpeg": DocumentType.IMAGE,
        "gif": DocumentType.IMAGE, "webp": DocumentType.IMAGE,
        "mp3": DocumentType.AUDIO, "wav": DocumentType.AUDIO, "m4a": DocumentType.AUDIO,
        "mp4": DocumentType.VIDEO, "webm": DocumentType.VIDEO,
    }
    return mapping.get(ext, DocumentType.UNKNOWN)


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    dataset_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Upload a document for ingestion."""
    dataset = await verify_dataset_access(db, current_user["sub"], dataset_id)

    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type .{ext} not supported. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    if file.content_type and file.content_type not in ALLOWED_MIME:
        raise HTTPException(
            status_code=400,
            detail=f"MIME type {file.content_type} not allowed",
        )

    # Store file temporarily - in production, save to S3/GCS
    os.makedirs("./data/uploads", exist_ok=True)
    file_path = f"./data/uploads/{uuid.uuid4()}_{file.filename}"
    content = await file.read()
    await scan_bytes(content)
    with open(file_path, "wb") as f:
        f.write(content)

    doc_type = detect_document_type(file.filename or "")

    document = Document(
        dataset_id=dataset.id,
        filename=file.filename or "unknown",
        file_type=ext,
        document_type=doc_type,
        storage_path=file_path,
        status=DocumentStatus.PENDING,
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)
    await log_action(
        db,
        action=AuditAction.UPLOAD,
        user_id=current_user["sub"],
        workspace_id=str(dataset.workspace_id),
        dataset_id=str(dataset.id),
        target_type="document",
        target_id=str(document.id),
        detail={"filename": document.filename, "size": len(content)},
    )

    # Queue ingestion in background
    background_tasks.add_task(ingest_document, str(document.id))

    return DocumentResponse(
        id=str(document.id),
        filename=document.filename,
        file_type=document.file_type,
        document_type=document.document_type.value,
        status=document.status.value,
        page_count=document.page_count,
        error_message=document.error_message,
        created_at=document.created_at.isoformat() if document.created_at else "",
    )


class IngestURLRequest(BaseModel):
    dataset_id: str
    url: HttpUrl


@router.post("/ingest-url", response_model=DocumentResponse)
async def ingest_url(
    data: IngestURLRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Ingest content from a web URL."""
    dataset = await verify_dataset_access(db, current_user["sub"], data.dataset_id)
    url_str = str(data.url)

    document = Document(
        dataset_id=dataset.id,
        filename=url_str[:200],
        file_type="url",
        document_type=DocumentType.URL,
        storage_path=url_str,
        status=DocumentStatus.PENDING,
        metadata_={"url": url_str},
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    # URL processor needs metadata with url - we store it in storage_path
    # Update pipeline to handle URL type: use URLProcessor with metadata
    from app.services.ingestion.pipeline import ingest_document_from_url
    background_tasks.add_task(ingest_document_from_url, str(document.id), url_str)

    return DocumentResponse(
        id=str(document.id),
        filename=document.filename,
        file_type=document.file_type,
        document_type=document.document_type.value,
        status=document.status.value,
        page_count=document.page_count,
        error_message=document.error_message,
        created_at=document.created_at.isoformat() if document.created_at else "",
    )


@router.get("/", response_model=list[DocumentResponse])
async def list_documents(
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List documents in a dataset."""
    await verify_dataset_access(db, current_user["sub"], dataset_id)

    result = await db.execute(
        select(Document)
        .where(Document.dataset_id == uuid.UUID(dataset_id))
        .order_by(Document.created_at.desc())
    )
    documents = result.scalars().all()

    return [
        DocumentResponse(
            id=str(d.id),
            filename=d.filename,
            file_type=d.file_type,
            document_type=d.document_type.value,
            status=d.status.value,
            page_count=d.page_count,
            error_message=d.error_message,
            created_at=d.created_at.isoformat() if d.created_at else "",
        )
        for d in documents
    ]


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get document by ID with optional preview."""
    result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    dataset_result = await db.execute(select(Dataset).where(Dataset.id == doc.dataset_id))
    dataset = dataset_result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    await verify_dataset_access(db, current_user["sub"], str(doc.dataset_id))

    return DocumentResponse(
        id=str(doc.id),
        filename=doc.filename,
        file_type=doc.file_type,
        document_type=doc.document_type.value,
        status=doc.status.value,
        page_count=doc.page_count,
        error_message=doc.error_message,
        created_at=doc.created_at.isoformat() if doc.created_at else "",
    )


@router.get("/{document_id}/preview")
async def get_document_preview(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get document text preview (first 5000 chars of extracted text)."""
    result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await verify_dataset_access(db, current_user["sub"], str(doc.dataset_id))

    preview = (doc.extracted_text or "")[:5000]
    return {"preview": preview, "total_length": len(doc.extracted_text or "")}


@router.get("/{document_id}/download/raw")
async def download_raw_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Download the originally uploaded file (ingestion stage)."""
    result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dataset = await verify_dataset_access(db, current_user["sub"], str(doc.dataset_id))

    # If storage_path is a URL (for URL ingestion), return 404 because no local file exists.
    if not doc.storage_path or doc.storage_path.startswith("http"):
        raise HTTPException(status_code=404, detail="No downloadable file for this document")
    if not os.path.exists(doc.storage_path):
        raise HTTPException(status_code=404, detail="Source file not found on server")

    filename = os.path.basename(doc.storage_path)
    await log_action(
        db,
        action=AuditAction.DOWNLOAD,
        user_id=current_user["sub"],
        workspace_id=str(dataset.workspace_id),
        dataset_id=str(doc.dataset_id),
        target_type="document",
        target_id=document_id,
        detail={"kind": "raw"},
    )
    return FileResponse(path=doc.storage_path, filename=filename)


@router.get("/{document_id}/download/chunks")
async def download_document_chunks(
    document_id: str,
    format: str = "json",
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Download chunked content (post-ingestion/pre-embedding).

    This is the data that gets embedded, so users can export it mid-pipeline.
    """
    result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await verify_dataset_access(db, current_user["sub"], str(doc.dataset_id))

    chunk_result = await db.execute(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == uuid.UUID(document_id))
        .order_by(DocumentChunk.chunk_index)
    )
    chunks = chunk_result.scalars().all()

    if format.lower() == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["chunk_index", "page_number", "start_char", "end_char", "content"])
        for c in chunks:
            writer.writerow([c.chunk_index, c.page_number, c.start_char, c.end_char, c.content or ""])
        buffer.seek(0)
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{document_id}_chunks.csv"'},
        )

    # Default: JSON
    data = [
        {
            "chunk_index": c.chunk_index,
            "page_number": c.page_number,
            "start_char": c.start_char,
            "end_char": c.end_char,
            "content": c.content,
            "metadata": c.metadata_ or {},
        }
        for c in chunks
    ]
    await log_action(
        db,
        action=AuditAction.DOWNLOAD,
        user_id=current_user["sub"],
        workspace_id=str(dataset.workspace_id),
        dataset_id=str(doc.dataset_id),
        target_type="document",
        target_id=document_id,
        detail={"kind": "chunks", "format": format},
    )
    return {"document_id": document_id, "chunk_count": len(data), "chunks": data}


@router.get("/{document_id}/download/embeddings")
async def download_document_embeddings(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Download embeddings for this document's chunks.
    Returns JSON with vector_id, chunk_index, page, and embedding array.
    """
    result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await verify_dataset_access(db, current_user["sub"], str(doc.dataset_id))

    chunk_result = await db.execute(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == uuid.UUID(document_id))
        .order_by(DocumentChunk.chunk_index)
    )
    chunks = chunk_result.scalars().all()
    vector_ids = [c.vector_id for c in chunks if c.vector_id]

    # Fetch embeddings from vector store
    dataset_result = await db.execute(select(Dataset).where(Dataset.id == doc.dataset_id))
    dataset = dataset_result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    store = get_vector_store(dataset.vector_namespace or f"ds_{dataset.id}")
    embeddings_map = await store.get_embeddings(vector_ids) if vector_ids else {}

    data = []
    for c in chunks:
        data.append(
            {
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "vector_id": c.vector_id,
                "embedding": embeddings_map.get(c.vector_id) if c.vector_id else None,
            }
        )
    await log_action(
        db,
        action=AuditAction.DOWNLOAD,
        user_id=current_user["sub"],
        workspace_id=str(dataset.workspace_id),
        dataset_id=str(doc.dataset_id),
        target_type="document",
        target_id=document_id,
        detail={"kind": "embeddings", "count": len(data)},
    )
    return {"document_id": document_id, "embedding_count": len(data), "embeddings": data}
