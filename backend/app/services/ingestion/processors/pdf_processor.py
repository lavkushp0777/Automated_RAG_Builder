"""PDF document processor using PyMuPDF."""
from typing import List
from app.services.ingestion.base import BaseDocumentProcessor, ExtractedDocument, ExtractedChunk


class PDFProcessor(BaseDocumentProcessor):
    @property
    def supported_types(self) -> List[str]:
        return ["pdf"]

    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        try:
            import fitz  # PyMuPDF
        except ImportError:
            import pdfplumber
            return await self._process_pdfplumber(file_path, metadata)

        doc = fitz.open(file_path)
        chunks = []
        full_text = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            if text.strip():
                full_text.append(text)
                chunks.append(ExtractedChunk(
                    content=text.strip(),
                    metadata={"page": page_num + 1, "source": file_path},
                    page_number=page_num + 1,
                ))
        doc.close()

        return ExtractedDocument(
            content="\n\n".join(full_text),
            chunks=chunks,
            metadata={"source": file_path, "page_count": len(chunks) or 1},
            page_count=len(chunks) or 1,
            document_type="pdf",
        )

    async def _process_pdfplumber(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        import pdfplumber
        chunks = []
        full_text = []
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                if text.strip():
                    full_text.append(text)
                    chunks.append(ExtractedChunk(
                        content=text.strip(),
                        metadata={"page": i + 1},
                        page_number=i + 1,
                    ))
        return ExtractedDocument(
            content="\n\n".join(full_text),
            chunks=chunks,
            metadata={"source": file_path, "page_count": len(chunks) or 1},
            page_count=len(chunks) or 1,
            document_type="pdf",
        )
