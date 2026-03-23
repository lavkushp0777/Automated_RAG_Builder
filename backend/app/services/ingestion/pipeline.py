"""Main ingestion pipeline - orchestrates processing, chunking, embedding, and storage."""
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.models.dataset import Dataset, Document, DocumentChunk, DocumentStatus
from app.services.ingestion.processors import get_processor_for_file
from app.services.ingestion.chunking import chunk_extracted_document
from app.services.embedding import EmbeddingService
from app.services.vectorstore import get_vector_store
import structlog

logger = structlog.get_logger()


async def _broadcast_status(dataset_id: str, document_id: str, status: str, progress: int = 0, error: str = None):
    """Broadcast ingestion status via WebSocket."""
    try:
        from app.api.websocket import broadcast_ingestion_status
        await broadcast_ingestion_status(str(dataset_id), document_id, status, progress, error)
    except Exception:
        pass


async def ingest_document(document_id: str):
    """Full ingestion pipeline for a document."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
        document = result.scalar_one_or_none()
        if not document:
            logger.error("document_not_found", document_id=document_id)
            return

        dataset_result = await db.execute(select(Dataset).where(Dataset.id == document.dataset_id))
        dataset = dataset_result.scalar_one_or_none()
        if not dataset:
            return

        try:
            document.status = DocumentStatus.PROCESSING
            await db.commit()
            await _broadcast_status(str(dataset.id), document_id, "processing", 10)

            # 1. Extract content
            processor = get_processor_for_file(document.filename)
            extracted = await processor.process(document.storage_path or "", {})

            if not extracted.content and not extracted.chunks:
                raise ValueError("No content extracted")

            # 2. Chunk
            chunks = chunk_extracted_document(
                extracted.chunks,
                chunk_size=dataset.chunk_size,
                chunk_overlap=dataset.chunk_overlap,
                strategy=dataset.chunking_strategy,
            )

            if not chunks:
                chunks = [extracted.chunks[0]] if extracted.chunks else []

            document.extracted_text = extracted.content[:50000]  # Limit stored text
            document.page_count = extracted.page_count
            document.metadata_ = extracted.metadata
            await db.flush()

            # 3. Generate embeddings and store
            embedding_service = EmbeddingService()
            vector_store = get_vector_store(dataset.vector_namespace or f"ds_{dataset.id}")

            total = len(chunks)
            for i, chunk in enumerate(chunks):
                prog = 10 + int(80 * (i + 1) / total) if total else 90
                await _broadcast_status(str(dataset.id), document_id, "processing", prog)
                embedding = await embedding_service.embed(chunk.content, model=dataset.embedding_model)
                chunk_id = str(uuid.uuid4())

                await vector_store.add(
                    id=chunk_id,
                    embedding=embedding,
                    metadata={
                        "document_id": str(document.id),
                        "content": chunk.content[:1000],
                        "page": chunk.page_number,
                        "chunk_index": i,
                    },
                )

                doc_chunk = DocumentChunk(
                    document_id=document.id,
                    content=chunk.content,
                    chunk_index=i,
                    page_number=chunk.page_number,
                    vector_id=chunk_id,
                    metadata_=chunk.metadata,
                )
                db.add(doc_chunk)

            document.status = DocumentStatus.COMPLETED
            document.error_message = None
            await _broadcast_status(str(dataset.id), document_id, "completed", 100)
            logger.info("ingestion_completed", document_id=document_id, chunks=len(chunks))

        except Exception as e:
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            await _broadcast_status(str(dataset.id), document_id, "failed", 0, str(e))
            logger.exception("ingestion_failed", document_id=document_id, error=str(e))

        await db.commit()


async def ingest_document_from_url(document_id: str, url: str):
    """Ingestion pipeline for URL documents."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
        document = result.scalar_one_or_none()
        if not document:
            return
        dataset_result = await db.execute(select(Dataset).where(Dataset.id == document.dataset_id))
        dataset = dataset_result.scalar_one_or_none()
        if not dataset:
            return
        try:
            document.status = DocumentStatus.PROCESSING
            await db.commit()
            await _broadcast_status(str(dataset.id), document_id, "processing", 10)

            from app.services.ingestion.processors.url_processor import URLProcessor
            processor = URLProcessor()
            extracted = await processor.process(url, {"url": url})

            if not extracted.content and not extracted.chunks:
                raise ValueError("No content extracted from URL")

            chunks = chunk_extracted_document(
                extracted.chunks,
                chunk_size=dataset.chunk_size,
                chunk_overlap=dataset.chunk_overlap,
                strategy=dataset.chunking_strategy,
            )
            if not chunks:
                chunks = [extracted.chunks[0]] if extracted.chunks else []

            document.extracted_text = extracted.content[:50000]
            document.page_count = extracted.page_count
            document.metadata_ = extracted.metadata
            await db.flush()

            embedding_service = EmbeddingService()
            vector_store = get_vector_store(dataset.vector_namespace or f"ds_{dataset.id}")
            total = len(chunks)
            for i, chunk in enumerate(chunks):
                prog = 10 + int(80 * (i + 1) / total) if total else 90
                await _broadcast_status(str(dataset.id), document_id, "processing", prog)
                embedding = await embedding_service.embed(chunk.content, model=dataset.embedding_model)
                chunk_id = str(uuid.uuid4())
                await vector_store.add(
                    id=chunk_id,
                    embedding=embedding,
                    metadata={
                        "document_id": str(document.id),
                        "content": chunk.content[:1000],
                        "page": chunk.page_number,
                        "chunk_index": i,
                    },
                )
                doc_chunk = DocumentChunk(
                    document_id=document.id,
                    content=chunk.content,
                    chunk_index=i,
                    page_number=chunk.page_number,
                    vector_id=chunk_id,
                    metadata_=chunk.metadata,
                )
                db.add(doc_chunk)

            document.status = DocumentStatus.COMPLETED
            document.error_message = None
            await _broadcast_status(str(dataset.id), document_id, "completed", 100)
        except Exception as e:
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            await _broadcast_status(str(dataset.id), document_id, "failed", 0, str(e))
        await db.commit()
