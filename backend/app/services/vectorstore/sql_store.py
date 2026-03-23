from typing import List, Tuple
import json

from sqlalchemy import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.document import Document
from app.services.embedding.service import embedding_service


def cosine(a: List[float], b: List[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5 or 1.0
    nb = sum(y * y for y in b) ** 0.5 or 1.0
    return dot / (na * nb)


async def add_document(session: AsyncSession, dataset_id: str, content: str) -> Document:
    vec = embedding_service.embed(content)
    doc = Document(dataset_id=dataset_id, content=content, embedding=embedding_service.dumps(vec))
    session.add(doc)
    await session.commit()
    await session.refresh(doc)
    return doc


async def query(session: AsyncSession, dataset_id: str, query_text: str, top_k: int = 3) -> List[Tuple[Document, float]]:
    qvec = embedding_service.embed(query_text)
    result = await session.execute(select(Document).where(Document.dataset_id == dataset_id))
    docs = result.scalars().all()
    scored = []
    for doc in docs:
        if not doc.embedding:
            continue
        dvec = embedding_service.loads(doc.embedding)
        scored.append((doc, cosine(qvec, dvec)))
    scored.sort(key=lambda t: t[1], reverse=True)
    return scored[:top_k]


async def get_embeddings(session: AsyncSession, ids: List[str]) -> dict:
    """SQL fallback does not store vectors separately; return empty map."""
    return {}
