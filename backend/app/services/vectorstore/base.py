"""Base vector store interface."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class BaseVectorStore(ABC):
    @abstractmethod
    async def add(self, id: str, embedding: List[float], metadata: dict) -> None:
        pass

    @abstractmethod
    async def add_batch(self, ids: List[str], embeddings: List[List[float]], metadatas: List[dict]) -> None:
        pass

    @abstractmethod
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter: Optional[dict] = None,
    ) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def delete(self, ids: List[str]) -> None:
        pass

    @abstractmethod
    async def get_embeddings(self, ids: List[str]) -> dict:
        """Return mapping of id -> embedding list."""
        pass
