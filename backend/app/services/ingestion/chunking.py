"""Chunking strategies for text splitting."""
from typing import List
from app.services.ingestion.base import ExtractedChunk


def recursive_chunk(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50,
    separators: List[str] = None,
) -> List[ExtractedChunk]:
    """Recursive character text splitter."""
    if not separators:
        separators = ["\n\n", "\n", ". ", " ", ""]

    chunks = []
    current = ""
    start = 0

    for char in text:
        current += char
        if len(current) >= chunk_size:
            # Try to split at separator
            split_pos = -1
            for sep in separators:
                if sep and sep in current[-chunk_size - chunk_overlap:]:
                    idx = current.rfind(sep, 0, len(current) - chunk_overlap)
                    if idx > 0:
                        split_pos = idx + len(sep)
                        break
            if split_pos < 0:
                split_pos = len(current) - chunk_overlap

            chunk_text = current[:split_pos].strip()
            if chunk_text:
                chunks.append(ExtractedChunk(
                    content=chunk_text,
                    metadata={"start_char": start, "end_char": start + len(chunk_text)},
                ))
            current = current[split_pos:]
            start = split_pos

    if current.strip():
        chunks.append(ExtractedChunk(
            content=current.strip(),
            metadata={"start_char": start, "end_char": start + len(current)},
        ))
    return chunks


def fixed_size_chunk(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50,
) -> List[ExtractedChunk]:
    """Fixed size chunking."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk_text = text[start:end]
        if chunk_text.strip():
            chunks.append(ExtractedChunk(
                content=chunk_text.strip(),
                metadata={"start_char": start, "end_char": end},
            ))
        start = end - chunk_overlap
        if start >= len(text):
            break
    return chunks


def chunk_extracted_document(
    chunks: List[ExtractedChunk],
    chunk_size: int,
    chunk_overlap: int,
    strategy: str = "recursive",
) -> List[ExtractedChunk]:
    """Apply chunking strategy to extracted chunks. May split large chunks."""
    result = []
    for c in chunks:
        if len(c.content) <= chunk_size:
            result.append(c)
        else:
            if strategy == "fixed":
                new_chunks = fixed_size_chunk(c.content, chunk_size, chunk_overlap)
            else:
                new_chunks = recursive_chunk(c.content, chunk_size, chunk_overlap)
            for i, nc in enumerate(new_chunks):
                nc.metadata = {**c.metadata, "chunk_index": i}
                if c.page_number:
                    nc.page_number = c.page_number
                result.append(nc)
    return result
