"""Embedding service with OpenAI, HuggingFace, and local model support."""
from typing import List, Union
from app.core.config import settings


class EmbeddingService:
    """Unified embedding interface for multiple providers."""

    def __init__(self, provider: str = None, model: str = None):
        self.provider = provider or settings.DEFAULT_EMBEDDING_PROVIDER
        self.model = model or settings.DEFAULT_EMBEDDING_MODEL

    async def embed(self, text: str, model: str = None) -> List[float]:
        """Embed single text. For batch, use embed_batch."""
        return (await self.embed_batch([text], model))[0]

    async def embed_batch(self, texts: List[str], model: str = None) -> List[List[float]]:
        """Embed batch of texts."""
        model = model or self.model
        provider = self.provider

        if provider == "openai":
            return await self._openai_embed(texts, model)
        elif provider in ("sentence-transformers", "huggingface"):
            return await self._hf_embed(texts, model)
        else:
            # Default to OpenAI
            return await self._openai_embed(texts, model)

    async def _openai_embed(self, texts: List[str], model: str) -> List[List[float]]:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        response = await client.embeddings.create(
            input=texts,
            model=model,
        )
        return [d.embedding for d in sorted(response.data, key=lambda x: x.index)]

    async def _hf_embed(self, texts: List[str], model: str) -> List[List[float]]:
        from sentence_transformers import SentenceTransformer
        model_obj = SentenceTransformer(model)
        embeddings = model_obj.encode(texts)
        return [e.tolist() for e in embeddings]
