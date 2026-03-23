"""ChromaDB vector store implementation."""
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings
from app.services.vectorstore.base import BaseVectorStore


class ChromaVectorStore(BaseVectorStore):
    def __init__(self, namespace: str = "default"):
        self.namespace = namespace.replace("-", "_").replace(":", "_")[:63]  # Chroma name limits
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=namespace,
            metadata={"hnsw:space": "cosine"},
        )

    async def add(self, id: str, embedding: List[float], metadata: dict) -> None:
        # Chroma metadata values must be str, int, float, bool; truncate long strings
        meta_clean = {}
        for k, v in metadata.items():
            if isinstance(v, (int, float, bool)):
                meta_clean[k] = v
            elif isinstance(v, str) and len(v) <= 1000:
                meta_clean[k] = v
            elif isinstance(v, str):
                meta_clean[k] = v[:1000]
        self.collection.add(
            ids=[id],
            embeddings=[embedding],
            metadatas=[meta_clean],
        )

    async def add_batch(self, ids: List[str], embeddings: List[List[float]], metadatas: List[dict]) -> None:
        meta_clean = []
        for m in metadatas:
            meta_clean.append({k: v for k, v in m.items() if isinstance(v, (str, int, float, bool))})
        self.collection.add(ids=ids, embeddings=embeddings, metadatas=meta_clean)

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter: Optional[dict] = None,
    ) -> List[Dict[str, Any]]:
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filter,
            include=["metadatas", "distances"],
        )
        out = []
        if results["ids"] and results["ids"][0]:
            for i, id in enumerate(results["ids"][0]):
                out.append({
                    "id": id,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "score": 1 - (results["distances"][0][i] if results["distances"] else 0),
                })
        return out

    async def delete(self, ids: List[str]) -> None:
        self.collection.delete(ids=ids)

    async def get_embeddings(self, ids: List[str]) -> dict:
        if not ids:
            return {}
        res = self.collection.get(ids=ids, include=["embeddings"])
        mapping = {}
        if res and res.get("ids"):
            for i, vid in enumerate(res["ids"]):
                mapping[vid] = res["embeddings"][i] if res.get("embeddings") else None
        return mapping


def get_vector_store(namespace: str) -> BaseVectorStore:
    """Factory - returns Chroma by default. Can switch based on config."""
    return ChromaVectorStore(namespace=namespace)
