"""DOCX text extraction processor using python-docx."""

from pathlib import Path
from docx import Document

from backend.core.logging_config import get_logger
from backend.models.entities import ExtractedPage, ExtractionResult
from backend.services.document_processor.base import BaseDocumentProcessor

logger = get_logger(__name__)


class DOCXProcessor(BaseDocumentProcessor):
    """Extracts paragraphs and tables from Word (.docx) documents."""

    def extract(self, file_path: Path) -> ExtractionResult:
        try:
            doc = Document(str(file_path))
        except Exception as exc:
            logger.warning("Failed to open DOCX %s: %s", file_path.name, exc)
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message=f"Invalid or corrupted DOCX file: {exc}",
            )

        sections: list[str] = []

        paragraph_count = 0
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraph_count += 1
                sections.append(text)

        table_count = 0
        for table_idx, table in enumerate(doc.tables, start=1):
            rows_text: list[str] = []
            for row in table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                if any(cells):
                    rows_text.append(" | ".join(cells))
            if rows_text:
                table_count += 1
                sections.append(f"[Table {table_idx}]\n" + "\n".join(rows_text))

        combined = "\n\n".join(sections).strip()
        if not combined:
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message="DOCX document contains no readable paragraphs or table text.",
            )

        return ExtractionResult(
            content=combined,
            pages=[
                ExtractedPage(
                    page_number=1,
                    text=combined,
                    metadata={"paragraph_count": paragraph_count, "table_count": table_count},
                )
            ],
            page_count=1,
            status="extracted",
            metadata={"paragraph_count": paragraph_count, "table_count": table_count},
        )
