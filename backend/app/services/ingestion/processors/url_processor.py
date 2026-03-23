"""URL/Web page processor using BeautifulSoup."""
from typing import List
from app.services.ingestion.base import BaseDocumentProcessor, ExtractedDocument, ExtractedChunk


class URLProcessor(BaseDocumentProcessor):
    """Process web URLs - fetches and extracts text content."""

    @property
    def supported_types(self) -> List[str]:
        return ["url", "html"]

    async def process(self, file_path: str, metadata: dict = None) -> ExtractedDocument:
        import httpx
        from bs4 import BeautifulSoup

        # file_path can be a URL when ingesting from URL
        url = metadata.get("url", file_path) if metadata else file_path
        if not url.startswith(("http://", "https://")):
            url = file_path

        async with httpx.AsyncClient(follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            html = resp.text

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        lines = [l for l in text.splitlines() if l.strip()]
        content = "\n\n".join(lines)

        chunks = [ExtractedChunk(content=content[:50000], metadata={"url": url, "source": url})]
        return ExtractedDocument(
            content=content,
            chunks=chunks,
            metadata={"source": url, "url": url},
            page_count=1,
            document_type="url",
        )
