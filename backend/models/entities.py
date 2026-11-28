"""Domain data models for projects, documents, extracted pages, and text chunks."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ExtractedPage:
    """Represents extracted text from a single page or logical section of a document."""

    page_number: int | None
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractionResult:
    """Structured output returned by any document format processor."""

    content: str
    pages: list[ExtractedPage] = field(default_factory=list)
    page_count: int = 0
    status: str = "extracted"  # extracted | ocr_required | failed
    error_message: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TextChunk:
    """Represents a single chunk produced by the text chunking module."""

    chunk_id: str
    document_id: str
    project_id: str
    filename: str
    chunk_index: int
    text: str
    page_number: int | None = None
    char_count: int = 0
    token_estimate: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.char_count = len(self.text)
        self.token_estimate = max(1, len(self.text.split()))


@dataclass
class DocumentModel:
    """Structured document record associated with a project."""

    id: str
    project_id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    file_hash: str
    storage_path: str
    upload_timestamp: str
    extracted_content: str = ""
    processing_status: str = "pending"
    page_count: int = 0
    chunk_count: int = 0
    chunks: list[TextChunk] = field(default_factory=list)
    error_message: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
