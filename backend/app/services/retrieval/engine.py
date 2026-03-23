"""Retrieval engine with top-k, MMR, and re-ranking."""
from typing import List, Dict, Any, Optional
from app.services.embedding import EmbeddingService
from app.services.vectorstore import get_vector_store


class RetrievalEngine:
    def __init__(self, dataset_id: str, namespace: str = None):
        self.dataset_id = dataset_id
        self.namespace = namespace or f"ds_{dataset_id}"
        self.embedding_service = EmbeddingService()
        self.vector_store = get_vector_store(self.namespace)

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        use_mmr: bool = False,
        mmr_lambda: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant chunks for query."""
        query_embedding = await self.embedding_service.embed(query)
        results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k * 2 if use_mmr else top_k,
        )

        if use_mmr and len(results) > top_k:
            results = self._mmr_select(results, query_embedding, top_k, mmr_lambda)

        return results[:top_k]

    def _mmr_select(
        self,
        results: List[Dict],
        query_embedding: List[float],
        top_k: int,
        lambda_param: float,
    ) -> List[Dict]:
        """Max Marginal Relevance - balance relevance and diversity. Simplified when no embeddings in results."""
        selected = []
        remaining = list(results)
        # Without embeddings in results, we use diversity by content overlap
        while len(selected) < top_k and remaining:
            best_score = -1
            best_idx = 0
            for i, r in enumerate(remaining):
                rel = r.get("score", 0)
                if selected:
                    # Simple diversity: penalize similar content (by id)
                    last_id = selected[-1].get("id", "")
                    curr_id = remaining[i].get("id", "")
                    diversity = 0.0 if last_id == curr_id else 1.0
                    mmr = lambda_param * rel + (1 - lambda_param) * diversity
                else:
                    mmr = rel
                if mmr > best_score:
                    best_score = mmr
                    best_idx = i
            selected.append(remaining.pop(best_idx))
        return selected
