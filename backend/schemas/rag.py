"""Pydantic schemas for RAG retrieval and grounded Q&A."""

from pydantic import BaseModel, Field


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000, description="Natural language question")
    top_k: int = Field(default=6, ge=1, le=20, description="Number of chunks to retrieve")
    document_id: str | None = Field(default=None, description="Optional document ID filter")


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    project_id: str
    filename: str
    chunk_index: int
    page_number: int | None = None
    text: str
    similarity_score: float


class RAGQueryResponse(BaseModel):
    query: str
    project_id: str
    answer: str
    grounded: bool
    llm_configured: bool
    sources: list[RetrievedChunk] = Field(default_factory=list)
    note: str | None = None
