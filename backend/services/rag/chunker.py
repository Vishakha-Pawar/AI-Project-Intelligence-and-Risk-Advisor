"""Configurable text chunking module preserving document and page metadata."""

import re
from backend.core.config import settings
from backend.models.entities import ExtractedPage, TextChunk


class TextChunker:
    """
    Splits extracted document pages into overlapping chunks while respecting
    sentence/word boundaries and preserving page and source metadata.
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> None:
        self.chunk_size = chunk_size if chunk_size is not None else settings.chunk_size
        self.chunk_overlap = chunk_overlap if chunk_overlap is not None else settings.chunk_overlap
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive.")
        if self.chunk_overlap < 0 or self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and < chunk_size.")

    def _split_text_with_overlap(self, text: str) -> list[str]:
        normalized = re.sub(r"\n{3,}", "\n\n", text).strip()
        if not normalized:
            return []

        if len(normalized) <= self.chunk_size:
            return [normalized]

        chunks: list[str] = []
        start = 0
        text_len = len(normalized)

        while start < text_len:
            end = min(start + self.chunk_size, text_len)
            if end < text_len:
                # Try breaking cleanly on paragraph, newline, sentence, or space boundary
                window = normalized[start:end]
                split_pos = max(
                    window.rfind("\n\n"),
                    window.rfind("\n"),
                    window.rfind(". "),
                    window.rfind(" "),
                )
                if split_pos > int(self.chunk_size * 0.4):
                    end = start + split_pos + 1

            piece = normalized[start:end].strip()
            if piece:
                chunks.append(piece)

            if end >= text_len:
                break

            next_start = end - self.chunk_overlap
            if next_start <= start:
                next_start = end
            start = next_start

        return chunks

    def chunk_pages(
        self,
        pages: list[ExtractedPage],
        document_id: str,
        project_id: str,
        filename: str,
    ) -> list[TextChunk]:
        """Create ordered TextChunk records from extracted pages."""
        all_chunks: list[TextChunk] = []
        chunk_index = 0

        for page in pages:
            pieces = self._split_text_with_overlap(page.text)
            for piece in pieces:
                chunk_id = f"{document_id}_chunk_{chunk_index}"
                all_chunks.append(
                    TextChunk(
                        chunk_id=chunk_id,
                        document_id=document_id,
                        project_id=project_id,
                        filename=filename,
                        chunk_index=chunk_index,
                        text=piece,
                        page_number=page.page_number,
                        metadata={
                            "document_id": document_id,
                            "project_id": project_id,
                            "filename": filename,
                            "chunk_index": chunk_index,
                            "page_number": page.page_number if page.page_number is not None else -1,
                        },
                    )
                )
                chunk_index += 1

        return all_chunks

    def chunk_text(
        self,
        text: str,
        document_id: str,
        project_id: str,
        filename: str,
        page_number: int | None = None,
    ) -> list[TextChunk]:
        """Convenience helper for chunking raw text when page splits are unavailable."""
        return self.chunk_pages(
            pages=[ExtractedPage(page_number=page_number, text=text)],
            document_id=document_id,
            project_id=project_id,
            filename=filename,
        )
