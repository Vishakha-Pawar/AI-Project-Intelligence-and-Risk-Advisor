"""Pydantic schemas for Document upload, metadata, and processing status."""

from typing import Any
from pydantic import BaseModel, Field


class ChunkMetadataResponse(BaseModel):
    id: str
    document_id: str
    project_id: str
    chunk_index: int
    page_number: int | None = None
    char_count: int
    token_estimate: int
    preview_text: str


class DocumentResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    upload_timestamp: str
    processing_status: str
    page_count: int = 0
    chunk_count: int = 0
    error_message: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentDetailResponse(DocumentResponse):
    extracted_content_preview: str = ""
    chunks: list[ChunkMetadataResponse] = Field(default_factory=list)


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    message: str
    duplicate: bool = False


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
