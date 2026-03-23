"""Base classes for document processors - plugin architecture."""
from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel


class ExtractedChunk(BaseModel):
    """Unified chunk schema for all document types."""
    content: str
    metadata: dict = {}
    page_number: Optional[int] = None
    start_char: Optional[int] = None
    end_char: Optional[int] = None


class ExtractedDocument(BaseModel):
    """Unified document schema after extraction."""
    content: str
    chunks: List[ExtractedChunk] = []
    metadata: dict = {}
    page_count: Optional[int] = None
    document_type: str = "unknown"


class BaseDocumentProcessor(ABC):
    """Abstract base for document type processors."""

    @property
    @abstractmethod
    def supported_types(self) -> List[str]:
        """List of supported file extensions or types."""
        pass

    @abstractmethod
    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        """Process file and return extracted document."""
        pass
