"""FastAPI endpoints for Document ingestion, inspection, and deletion."""

from fastapi import APIRouter, File, HTTPException, UploadFile
from backend.core.logging_config import get_logger
from backend.core.security import FileValidationError
from backend.schemas.document import (
    ChunkMetadataResponse,
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from backend.services.document_processor.service import DocumentIngestionService
from backend.services.rag.rag_service import get_shared_rag_service

logger = get_logger(__name__)
router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["Documents"])

def _get_services():
    rag = get_shared_rag_service()
    return rag.ingestion, rag


def _to_doc_response(doc) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        project_id=doc.project_id,
        filename=doc.filename,
        original_filename=doc.original_filename,
        file_type=doc.file_type,
        file_size=doc.file_size,
        upload_timestamp=doc.upload_timestamp,
        processing_status=doc.processing_status,
        page_count=doc.page_count,
        chunk_count=doc.chunk_count,
        error_message=doc.error_message,
        metadata=doc.metadata,
    )


@router.post("/upload", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    project_id: str,
    file: UploadFile = File(...),
) -> DocumentUploadResponse:
    """Upload, extract, and index a project document (PDF, DOCX, CSV, TXT)."""
    ingestion, rag = _get_services()
    try:
        content = await file.read()
        doc, extraction, is_dup = ingestion.ingest_upload(
            project_id=project_id,
            original_filename=file.filename or "unknown",
            content=content,
        )

        # Automatically index in ChromaDB if extraction succeeded
        if doc.processing_status == "extracted" and not is_dup:
            doc = rag.index_document(project_id, doc.id)

        msg = (
            "Duplicate document detected; existing record reused."
            if is_dup
            else f"Document successfully uploaded and {doc.processing_status} ({doc.chunk_count} chunks indexed)."
        )
        return DocumentUploadResponse(
            document=_to_doc_response(doc),
            message=msg,
            duplicate=is_dup,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("Upload failed for file %s in project %s", file.filename, project_id)
        raise HTTPException(status_code=500, detail=f"Failed to process document: {exc}")


@router.get("", response_model=DocumentListResponse)
def list_documents(project_id: str) -> DocumentListResponse:
    """List all uploaded documents for a project."""
    ingestion, _ = _get_services()
    try:
        docs = ingestion.list_documents(project_id)
        return DocumentListResponse(documents=[_to_doc_response(d) for d in docs])
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document_details(project_id: str, document_id: str) -> DocumentDetailResponse:
    """Get document details including extracted preview and indexed chunk breakdown."""
    ingestion, _ = _get_services()
    try:
        doc = ingestion.get_document(project_id, document_id)
        chunks_raw = ingestion.list_document_chunks(project_id, document_id)
        chunks = [
            ChunkMetadataResponse(
                id=c["id"],
                document_id=c["document_id"],
                project_id=c["project_id"],
                chunk_index=c["chunk_index"],
                page_number=c["page_number"],
                char_count=c["char_count"],
                token_estimate=c["token_estimate"],
                preview_text=c["preview_text"],
            )
            for c in chunks_raw
        ]
        return DocumentDetailResponse(
            **_to_doc_response(doc).model_dump(),
            extracted_content_preview=doc.extracted_content[:1000] + ("..." if len(doc.extracted_content) > 1000 else ""),
            chunks=chunks,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{document_id}/process", response_model=DocumentResponse)
def reprocess_document(project_id: str, document_id: str) -> DocumentResponse:
    """Re-extract text and re-index vectors for an existing document."""
    ingestion, rag = _get_services()
    try:
        doc, extraction = ingestion.re_extract_document(project_id, document_id)
        if doc.processing_status == "extracted":
            doc = rag.index_document(project_id, document_id)
        return _to_doc_response(doc)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Reprocessing failed: {exc}")


@router.delete("/{document_id}", status_code=204)
def delete_document(project_id: str, document_id: str) -> None:
    """Delete a document, its disk file, its SQLite metadata, and its ChromaDB vectors."""
    ingestion, rag = _get_services()
    try:
        rag.delete_document_index(project_id, document_id)
        ingestion.delete_document(project_id, document_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.exception("Failed to delete document %s from project %s", document_id, project_id)
        raise HTTPException(status_code=500, detail=f"Deletion failed: {exc}")
