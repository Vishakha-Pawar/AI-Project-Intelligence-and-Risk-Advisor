"""PDF text extraction processor using PyMuPDF."""

from pathlib import Path
import pymupdf

from backend.core.logging_config import get_logger
from backend.models.entities import ExtractedPage, ExtractionResult
from backend.services.document_processor.base import BaseDocumentProcessor

logger = get_logger(__name__)


class PDFProcessor(BaseDocumentProcessor):
    """Extracts page-indexed text from PDF documents and flags scanned/image-only PDFs."""

    def extract(self, file_path: Path) -> ExtractionResult:
        try:
            doc = pymupdf.open(str(file_path))
        except Exception as exc:
            logger.warning("Failed to open PDF %s: %s", file_path.name, exc)
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message=f"Invalid or corrupted PDF file: {exc}",
            )

        pages: list[ExtractedPage] = []
        total_images = 0
        try:
            page_count = len(doc)
            if page_count == 0:
                return ExtractionResult(
                    content="",
                    pages=[],
                    page_count=0,
                    status="failed",
                    error_message="PDF contains 0 pages.",
                )

            for index in range(page_count):
                page = doc[index]
                page_num = index + 1
                raw_text = (page.get_text("text") or "").strip()
                total_images += len(page.get_images(full=False))
                if raw_text:
                    pages.append(
                        ExtractedPage(
                            page_number=page_num,
                            text=raw_text,
                            metadata={"page_number": page_num},
                        )
                    )
        except Exception as exc:
            logger.exception("Error reading PDF pages from %s", file_path.name)
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message=f"Error extracting PDF pages: {exc}",
            )
        finally:
            doc.close()

        combined_text = "\n\n".join(
            f"[Page {p.page_number}]\n{p.text}" for p in pages
        ).strip()

        if not combined_text:
            reason = (
                "Scanned or image-only PDF detected (no extractable text layer; OCR required)."
                if total_images > 0 or page_count > 0
                else "No extractable text found in PDF."
            )
            return ExtractionResult(
                content="",
                pages=[],
                page_count=page_count,
                status="ocr_required",
                error_message=reason,
                metadata={"page_count": page_count, "image_count": total_images},
            )

        return ExtractionResult(
            content=combined_text,
            pages=pages,
            page_count=page_count,
            status="extracted",
            metadata={
                "page_count": page_count,
                "pages_with_text": len(pages),
                "image_count": total_images,
            },
        )
