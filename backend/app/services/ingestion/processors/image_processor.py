"""Image processor with OCR (Tesseract or EasyOCR)."""
from typing import List
from app.services.ingestion.base import BaseDocumentProcessor, ExtractedDocument, ExtractedChunk


class ImageProcessor(BaseDocumentProcessor):
    @property
    def supported_types(self) -> List[str]:
        return ["png", "jpg", "jpeg", "gif", "webp", "bmp"]

    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        try:
            import pytesseract
            from PIL import Image
            img = Image.open(file_path)
            text = pytesseract.image_to_string(img)
        except Exception:
            try:
                import easyocr
                reader = easyocr.Reader(["en"])
                result = reader.readtext(file_path)
                text = "\n".join([r[1] for r in result])
            except Exception:
                text = "[OCR not available - install pytesseract or easyocr]"

        chunks = [ExtractedChunk(content=text.strip() or "No text extracted", metadata={"source": file_path})]
        return ExtractedDocument(
            content=text,
            chunks=chunks,
            metadata={"source": file_path},
            page_count=1,
            document_type="image",
        )
