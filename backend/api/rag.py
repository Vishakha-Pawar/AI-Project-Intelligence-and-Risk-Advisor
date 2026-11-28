"""FastAPI endpoints for RAG retrieval testing and project knowledge base stats."""

from fastapi import APIRouter, HTTPException
from backend.database.db import get_connection
from backend.schemas.rag import RAGQueryRequest, RetrievedChunk
from backend.services.rag.rag_service import get_shared_rag_service

router = APIRouter(prefix="/api/projects/{project_id}", tags=["RAG & Knowledge Base"])

def _get_services():
    rag = get_shared_rag_service()
    return rag.ingestion, rag


@router.post("/rag/query")
def query_retrieval(project_id: str, payload: RAGQueryRequest) -> dict:
    """
    Execute semantic similarity search strictly filtered by project_id.
    Demonstrates vector retrieval with similarity scores and page citations
    without invoking generative AI (Milestone 1 requirement).
    """
    ingestion, rag = _get_services()
    try:
        ingestion.ensure_project_exists(project_id)
        chunks = rag.retrieve_context(
            project_id=project_id,
            query=payload.query,
            top_k=payload.top_k,
            document_id=payload.document_id,
        )
        return {
            "query": payload.query,
            "project_id": project_id,
            "total_retrieved": len(chunks),
            "top_k": payload.top_k,
            "document_id_filter": payload.document_id,
            "chunks": [c.model_dump() for c in chunks],
        }
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Retrieval query failed: {exc}")


@router.get("/stats")
def get_project_stats(project_id: str) -> dict:
    """Return document ingestion metrics and knowledge base chunk counts."""
    ingestion, _ = _get_services()
    try:
        ingestion.ensure_project_exists(project_id)
        with get_connection() as conn:
            # Document stats
            doc_rows = conn.execute(
                """
                SELECT file_type, processing_status, COUNT(*) as count, SUM(chunk_count) as total_chunks
                FROM documents
                WHERE project_id = ?
                GROUP BY file_type, processing_status
                """,
                (project_id,),
            ).fetchall()

            total_docs = conn.execute(
                "SELECT COUNT(*) FROM documents WHERE project_id = ?",
                (project_id,),
            ).fetchone()[0]

            total_chunks = conn.execute(
                "SELECT COUNT(*) FROM document_chunks WHERE project_id = ?",
                (project_id,),
            ).fetchone()[0]

            by_type: dict[str, int] = {}
            by_status: dict[str, int] = {}
            for r in doc_rows:
                ft = r["file_type"]
                st = r["processing_status"]
                by_type[ft] = by_type.get(ft, 0) + r["count"]
                by_status[st] = by_status.get(st, 0) + r["count"]

            return {
                "project_id": project_id,
                "total_documents": total_docs,
                "total_chunks": total_chunks,
                "documents_by_type": by_type,
                "documents_by_status": by_status,
            }
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
