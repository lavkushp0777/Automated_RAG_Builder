"""Audio/Video processor using Whisper for transcription."""
from typing import List
from app.services.ingestion.base import BaseDocumentProcessor, ExtractedDocument, ExtractedChunk


class AudioProcessor(BaseDocumentProcessor):
    """Transcribe audio/video using OpenAI Whisper."""

    @property
    def supported_types(self) -> List[str]:
        return ["mp3", "wav", "m4a", "mp4", "webm", "ogg", "flac"]

    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        try:
            import whisper
            model = whisper.load_model("base")
            result = model.transcribe(file_path)
            text = result.get("text", "").strip()
        except Exception as e:
            text = f"[Transcription failed: {e}. Install: pip install openai-whisper]"

        if not text:
            text = "[No speech detected]"

        chunks = [ExtractedChunk(content=text, metadata={"source": file_path})]
        return ExtractedDocument(
            content=text,
            chunks=chunks,
            metadata={"source": file_path},
            page_count=1,
            document_type="audio",
        )
