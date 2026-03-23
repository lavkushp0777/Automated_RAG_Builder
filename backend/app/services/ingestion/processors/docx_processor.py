"""Word document processor using python-docx."""
from typing import List
from app.services.ingestion.base import BaseDocumentProcessor, ExtractedDocument, ExtractedChunk


class DocxProcessor(BaseDocumentProcessor):
    @property
    def supported_types(self) -> List[str]:
        return ["docx", "doc"]

    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        from docx import Document as DocxDocument

        doc = DocxDocument(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        content = "\n\n".join(paragraphs)

        chunks = []
        for i, para in enumerate(paragraphs):
            if para.strip():
                chunks.append(ExtractedChunk(
                    content=para.strip(),
                    metadata={"paragraph": i + 1},
                    page_number=None,
                ))

        return ExtractedDocument(
            content=content,
            chunks=chunks if chunks else [ExtractedChunk(content=content, metadata={})],
            metadata={"source": file_path},
            page_count=None,
            document_type="docx",
        )
