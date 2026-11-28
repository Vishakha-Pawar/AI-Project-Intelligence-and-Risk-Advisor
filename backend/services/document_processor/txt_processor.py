"""Plain text (.txt) extraction processor with safe encoding handling."""

from pathlib import Path
from backend.core.logging_config import get_logger
from backend.models.entities import ExtractedPage, ExtractionResult
from backend.services.document_processor.base import BaseDocumentProcessor

logger = get_logger(__name__)


class TXTProcessor(BaseDocumentProcessor):
    """Reads plain text files using UTF-8 with safe fallback encodings."""

    def extract(self, file_path: Path) -> ExtractionResult:
        raw_bytes = file_path.read_bytes()
        if b"\x00" in raw_bytes:
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message="File appears to contain binary null bytes and is not valid plain text.",
            )

        decoded: str | None = None
        used_encoding = "utf-8"
        for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                decoded = raw_bytes.decode(enc)
                used_encoding = enc
                break
            except UnicodeDecodeError:
                continue

        if decoded is None:
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message="Unable to decode text file using UTF-8 or standard fallback encodings.",
            )

        cleaned = decoded.strip()
        if not cleaned:
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message="Text file contains only whitespace.",
            )

        line_count = len(cleaned.splitlines())
        return ExtractionResult(
            content=cleaned,
            pages=[
                ExtractedPage(
                    page_number=1,
                    text=cleaned,
                    metadata={"encoding": used_encoding, "line_count": line_count},
                )
            ],
            page_count=1,
            status="extracted",
            metadata={"encoding": used_encoding, "line_count": line_count},
        )
