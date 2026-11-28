"""Document ingestion service managing validation, storage, extraction, and metadata."""

import json
import uuid
from pathlib import Path
from typing import Any

from backend.core.logging_config import get_logger
from backend.core.security import (
    FileValidationError,
    compute_sha256,
    validate_file_bytes,
    validate_file_extension,
)
from backend.database.db import get_connection
from backend.models.entities import DocumentModel, ExtractionResult, utc_now_iso
from backend.services.document_processor.base import BaseDocumentProcessor
from backend.services.document_processor.csv_processor import CSVProcessor
from backend.services.document_processor.docx_processor import DOCXProcessor
from backend.services.document_processor.pdf_processor import PDFProcessor
from backend.services.document_processor.txt_processor import TXTProcessor
from backend.utils.file_utils import delete_stored_file, save_uploaded_bytes

logger = get_logger(__name__)

_PROCESSORS: dict[str, BaseDocumentProcessor] = {
    ".pdf": PDFProcessor(),
    ".docx": DOCXProcessor(),
    ".csv": CSVProcessor(),
    ".txt": TXTProcessor(),
}


def get_processor_for_extension(ext: str) -> BaseDocumentProcessor:
    processor = _PROCESSORS.get(ext.lower())
    if not processor:
        raise FileValidationError(f"No processor registered for extension '{ext}'.")
    return processor


def _row_to_document(row: Any) -> DocumentModel:
    metadata = {}
    if row["metadata_json"]:
        try:
            metadata = json.loads(row["metadata_json"])
        except json.JSONDecodeError:
            metadata = {}
    return DocumentModel(
        id=row["id"],
        project_id=row["project_id"],
        filename=row["filename"],
        original_filename=row["original_filename"],
        file_type=row["file_type"],
        file_size=row["file_size"],
        file_hash=row["file_hash"],
        storage_path=row["storage_path"],
        upload_timestamp=row["upload_timestamp"],
        extracted_content=row["extracted_content"] or "",
        processing_status=row["processing_status"],
        page_count=row["page_count"] or 0,
        chunk_count=row["chunk_count"] or 0,
        error_message=row["error_message"],
        metadata=metadata,
    )


class DocumentIngestionService:
    """Handles document upload validation, duplicate checks, text extraction, and SQLite persistence."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    def ensure_project_exists(self, project_id: str) -> None:
        with get_connection(self.db_path) as conn:
            row = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
            if not row:
                raise LookupError(f"Project '{project_id}' not found.")

    def ingest_upload(
        self, project_id: str, original_filename: str, content: bytes
    ) -> tuple[DocumentModel, ExtractionResult, bool]:
        """
        Validate, store, and extract text from an uploaded file.
        Returns (document_model, extraction_result, is_duplicate).
        """
        self.ensure_project_exists(project_id)
        ext = validate_file_extension(original_filename)
        validate_file_bytes(content, ext)
        file_hash = compute_sha256(content)

        # Duplicate upload detection scoped to this project
        with get_connection(self.db_path) as conn:
            existing = conn.execute(
                "SELECT * FROM documents WHERE project_id = ? AND file_hash = ?",
                (project_id, file_hash),
            ).fetchone()
            if existing:
                doc = _row_to_document(existing)
                logger.info(
                    "Duplicate upload detected for project %s: %s (existing id=%s)",
                    project_id,
                    original_filename,
                    doc.id,
                )
                return doc, ExtractionResult(
                    content=doc.extracted_content,
                    page_count=doc.page_count,
                    status=doc.processing_status,
                    error_message=doc.error_message,
                    metadata=doc.metadata,
                ), True

        stored_filename, storage_path = save_uploaded_bytes(project_id, original_filename, content)
        processor = get_processor_for_extension(ext)
        extraction = processor.extract(storage_path)

        doc_id = f"doc_{uuid.uuid4().hex[:12]}"
        now = utc_now_iso()
        doc = DocumentModel(
            id=doc_id,
            project_id=project_id,
            filename=stored_filename,
            original_filename=Path(original_filename).name,
            file_type=ext.lstrip(".").upper(),
            file_size=len(content),
            file_hash=file_hash,
            storage_path=str(storage_path),
            upload_timestamp=now,
            extracted_content=extraction.content,
            processing_status=extraction.status,
            page_count=extraction.page_count,
            chunk_count=0,
            error_message=extraction.error_message,
            metadata=extraction.metadata,
        )

        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    id, project_id, filename, original_filename, file_type,
                    file_size, file_hash, storage_path, upload_timestamp,
                    extracted_content, page_count, chunk_count,
                    processing_status, error_message, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc.id,
                    doc.project_id,
                    doc.filename,
                    doc.original_filename,
                    doc.file_type,
                    doc.file_size,
                    doc.file_hash,
                    doc.storage_path,
                    doc.upload_timestamp,
                    doc.extracted_content,
                    doc.page_count,
                    doc.chunk_count,
                    doc.processing_status,
                    doc.error_message,
                    json.dumps(doc.metadata),
                ),
            )

        logger.info(
            "Ingested document %s (%s, status=%s) for project %s",
            doc.original_filename,
            doc.id,
            doc.processing_status,
            project_id,
        )
        return doc, extraction, False

    def re_extract_document(self, project_id: str, document_id: str) -> tuple[DocumentModel, ExtractionResult]:
        """Re-run text extraction for an existing stored document."""
        doc = self.get_document(project_id, document_id)
        file_path = Path(doc.storage_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Stored file missing on disk for document '{document_id}'.")

        ext = f".{doc.file_type.lower()}"
        processor = get_processor_for_extension(ext)
        extraction = processor.extract(file_path)

        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                UPDATE documents
                SET extracted_content = ?, page_count = ?, processing_status = ?,
                    error_message = ?, metadata_json = ?
                WHERE id = ? AND project_id = ?
                """,
                (
                    extraction.content,
                    extraction.page_count,
                    extraction.status,
                    extraction.error_message,
                    json.dumps(extraction.metadata),
                    document_id,
                    project_id,
                ),
            )
        return self.get_document(project_id, document_id), extraction

    def update_indexing_status(
        self,
        project_id: str,
        document_id: str,
        status: str,
        chunk_count: int,
        error_message: str | None = None,
    ) -> DocumentModel:
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                UPDATE documents
                SET processing_status = ?, chunk_count = ?, error_message = ?
                WHERE id = ? AND project_id = ?
                """,
                (status, chunk_count, error_message, document_id, project_id),
            )
        return self.get_document(project_id, document_id)

    def get_document(self, project_id: str, document_id: str) -> DocumentModel:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE id = ? AND project_id = ?",
                (document_id, project_id),
            ).fetchone()
            if not row:
                raise LookupError(f"Document '{document_id}' not found in project '{project_id}'.")
            return _row_to_document(row)

    def list_documents(self, project_id: str) -> list[DocumentModel]:
        self.ensure_project_exists(project_id)
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM documents WHERE project_id = ? ORDER BY upload_timestamp DESC",
                (project_id,),
            ).fetchall()
            return [_row_to_document(r) for r in rows]

    def list_document_chunks(self, project_id: str, document_id: str) -> list[dict[str, Any]]:
        self.get_document(project_id, document_id)
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, document_id, project_id, chunk_index, page_number,
                       char_count, token_estimate, preview_text
                FROM document_chunks
                WHERE document_id = ? AND project_id = ?
                ORDER BY chunk_index ASC
                """,
                (document_id, project_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_document(self, project_id: str, document_id: str) -> None:
        doc = self.get_document(project_id, document_id)
        delete_stored_file(doc.storage_path)
        with get_connection(self.db_path) as conn:
            conn.execute(
                "DELETE FROM documents WHERE id = ? AND project_id = ?",
                (document_id, project_id),
            )
        logger.info("Deleted document %s from project %s", document_id, project_id)
