"""CSV/Excel processor using pandas."""
from typing import List
from app.services.ingestion.base import BaseDocumentProcessor, ExtractedDocument, ExtractedChunk


class CSVProcessor(BaseDocumentProcessor):
    @property
    def supported_types(self) -> List[str]:
        return ["csv", "xlsx", "xls"]

    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        import pandas as pd

        ext = file_path.rsplit(".", 1)[-1].lower()
        if ext == "csv":
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)

        # Convert to text representation
        text = df.to_string()
        chunks = [ExtractedChunk(content=text, metadata={"rows": len(df), "columns": list(df.columns)})]

        return ExtractedDocument(
            content=text,
            chunks=chunks,
            metadata={"source": file_path, "rows": len(df), "columns": list(df.columns)},
            page_count=1,
            document_type="csv" if ext == "csv" else "xlsx",
        )
