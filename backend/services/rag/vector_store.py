"""Persistent ChromaDB vector store wrapper with project-level isolation."""

from pathlib import Path
from typing import Any
import chromadb

from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.models.entities import TextChunk
from backend.schemas.rag import RetrievedChunk

logger = get_logger(__name__)


class VectorStore:
    """Manages persistent ChromaDB indexing, filtering, and deletion."""

    COLLECTION_NAME = "project_documents"

    def __init__(self, persist_dir: Path | None = None) -> None:
        target_dir = persist_dir or settings.chroma_persist_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(target_dir),
            settings=chromadb.config.Settings(anonymized_telemetry=False, is_persistent=True),
        )
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(self, chunks: list[TextChunk], embeddings: list[list[float]]) -> int:
        """Index or update document chunks safely without creating duplicates."""
        if not chunks:
            return 0
        if len(chunks) != len(embeddings):
            raise ValueError("Chunks and embeddings count mismatch.")

        # Ensure stale chunks for the same document are cleared before re-indexing
        doc_ids = {c.document_id for c in chunks}
        for doc_id in doc_ids:
            self.delete_document_vectors(doc_id)

        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        metadatas: list[dict[str, Any]] = [
            {
                "document_id": c.document_id,
                "project_id": c.project_id,
                "filename": c.filename,
                "chunk_index": int(c.chunk_index),
                "page_number": int(c.page_number) if c.page_number is not None else -1,
            }
            for c in chunks
        ]

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        logger.info("Upserted %d chunks into ChromaDB collection '%s'", len(chunks), self.COLLECTION_NAME)
        return len(chunks)

    def delete_document_vectors(self, document_id: str) -> None:
        """Delete all vectors belonging to a specific document."""
        try:
            self.collection.delete(where={"document_id": document_id})
        except Exception as exc:
            logger.warning("Failed deleting vectors for document %s: %s", document_id, exc)

    def delete_project_vectors(self, project_id: str) -> None:
        """Delete all vectors belonging to a project."""
        try:
            self.collection.delete(where={"project_id": project_id})
        except Exception as exc:
            logger.warning("Failed deleting vectors for project %s: %s", project_id, exc)

    def query(
        self,
        query_embedding: list[float],
        project_id: str,
        top_k: int = 6,
        document_id: str | None = None,
    ) -> list[RetrievedChunk]:
        """Run semantic similarity search strictly scoped to project_id (and optional document_id)."""
        if document_id:
            where_filter: dict[str, Any] = {
                "$and": [{"project_id": project_id}, {"document_id": document_id}]
            }
        else:
            where_filter = {"project_id": project_id}

        total_count = self.collection.count()
        if total_count == 0:
            return []

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, total_count),
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        ids_list = (results.get("ids") or [[]])[0]
        docs_list = (results.get("documents") or [[]])[0]
        metas_list = (results.get("metadatas") or [[]])[0]
        dist_list = (results.get("distances") or [[]])[0]

        retrieved: list[RetrievedChunk] = []
        for chunk_id, text, meta, dist in zip(ids_list, docs_list, metas_list, dist_list):
            page_raw = meta.get("page_number", -1)
            page_num = int(page_raw) if isinstance(page_raw, (int, float)) and int(page_raw) > 0 else None
            similarity = max(0.0, round(1.0 - float(dist), 4))
            retrieved.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    document_id=str(meta.get("document_id", "")),
                    project_id=str(meta.get("project_id", "")),
                    filename=str(meta.get("filename", "")),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    page_number=page_num,
                    text=text,
                    similarity_score=similarity,
                )
            )
        return retrieved
