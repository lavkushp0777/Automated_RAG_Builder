"""Vector store abstraction - Chroma, FAISS, Pinecone, Weaviate, Milvus."""
from app.services.vectorstore.chroma_store import get_vector_store

__all__ = ["get_vector_store"]
