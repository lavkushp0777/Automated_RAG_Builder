"""Plain text processor."""
from typing import List
from app.services.ingestion.base import BaseDocumentProcessor, ExtractedDocument, ExtractedChunk


class TextProcessor(BaseDocumentProcessor):
    @property
    def supported_types(self) -> List[str]:
        return ["txt", "md", "json", "xml", "html"]

    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        chunks = [ExtractedChunk(content=content.strip(), metadata={"source": file_path})]
        return ExtractedDocument(
            content=content,
            chunks=chunks,
            metadata={"source": file_path},
            page_count=1,
            document_type="text",
        )
