"""Document processors - one per data type."""
from app.services.ingestion.processors.pdf_processor import PDFProcessor
from app.services.ingestion.processors.text_processor import TextProcessor
from app.services.ingestion.processors.docx_processor import DocxProcessor
from app.services.ingestion.processors.csv_processor import CSVProcessor
from app.services.ingestion.processors.image_processor import ImageProcessor
from app.services.ingestion.processors.url_processor import URLProcessor
from app.services.ingestion.processors.audio_processor import AudioProcessor

PROCESSORS = [
    PDFProcessor(),
    DocxProcessor(),
    TextProcessor(),
    CSVProcessor(),
    ImageProcessor(),
    AudioProcessor(),
    URLProcessor(),
]


def get_processor_for_file(filename: str):
    """Get appropriate processor for file type."""
    if filename.startswith(("http://", "https://")):
        from app.services.ingestion.processors.url_processor import URLProcessor
        return next((p for p in PROCESSORS if isinstance(p, URLProcessor)), TextProcessor())
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    for processor in PROCESSORS:
        if ext in processor.supported_types:
            return processor
    return TextProcessor()  # Fallback
