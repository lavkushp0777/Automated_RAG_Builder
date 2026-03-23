"""RAG Query Engine - full pipeline: retrieve -> prompt -> generate."""
import uuid
from typing import AsyncGenerator, Dict, Any, Optional
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.models.dataset import Dataset
from app.services.retrieval.engine import RetrievalEngine
from app.services.llm.orchestrator import LLMOrchestrator


class QueryEngine:
    def __init__(self, llm_provider: str = None, llm_model: str = None, openai_key: str = None, anthropic_key: str = None):
        self.llm = LLMOrchestrator(
            provider=llm_provider,
            model=llm_model,
            openai_api_key=openai_key,
            anthropic_api_key=anthropic_key,
        )

    async def _get_namespace(self, dataset_id: str) -> str:
        async with AsyncSessionLocal() as db:
            r = await db.execute(select(Dataset).where(Dataset.id == uuid.UUID(dataset_id)))
            ds = r.scalar_one_or_none()
            return (ds.vector_namespace or f"ds_{dataset_id}") if ds else f"ds_{dataset_id}"

    async def query(
        self,
        query: str,
        dataset_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """Execute RAG query and return full response."""
        context_chunks = []
        if dataset_id:
            namespace = await self._get_namespace(dataset_id)
            retrieval = RetrievalEngine(dataset_id=dataset_id, namespace=namespace)
            context_chunks = await retrieval.retrieve(query, top_k=top_k)

        context = "\n\n---\n\n".join(
            c.get("metadata", {}).get("content", str(c))
            for c in context_chunks
        )

        answer = await self.llm.generate(
            prompt=query,
            context=context or "No relevant context found.",
            system_prompt="Answer the question based only on the context provided. Cite sources when possible.",
        )

        sources = [
            {"document": c.get("metadata", {}).get("document_id", ""), "page": c.get("metadata", {}).get("page"), "score": c.get("score")}
            for c in context_chunks
        ]

        return {"content": answer, "sources": sources}

    async def query_stream(
        self,
        query: str,
        dataset_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        top_k: int = 5,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream RAG response."""
        context_chunks = []
        if dataset_id:
            namespace = await self._get_namespace(dataset_id)
            retrieval = RetrievalEngine(dataset_id=dataset_id, namespace=namespace)
            context_chunks = await retrieval.retrieve(query, top_k=top_k)

        context = "\n\n---\n\n".join(
            c.get("metadata", {}).get("content", str(c))
            for c in context_chunks
        )

        sources = [
            {"document": c.get("metadata", {}).get("document_id", ""), "page": c.get("metadata", {}).get("page"), "score": c.get("score")}
            for c in context_chunks
        ]

        yield {"type": "sources", "sources": sources}

        async for chunk in self.llm.generate_stream(
            prompt=query,
            context=context or "No relevant context found.",
            system_prompt="Answer the question based only on the context provided. Cite sources when possible.",
        ):
            yield {"type": "content", "content": chunk}
