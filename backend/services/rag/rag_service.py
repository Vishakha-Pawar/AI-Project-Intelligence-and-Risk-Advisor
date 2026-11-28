"""RAG retrieval and indexing orchestration service."""

import json
from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.core.security import wrap_untrusted_document_text
from backend.database.db import get_connection
from backend.models.entities import DocumentModel, TextChunk, utc_now_iso
from backend.schemas.rag import RAGQueryResponse, RetrievedChunk
from backend.services.document_processor.service import DocumentIngestionService
from backend.services.rag.chunker import TextChunker
from backend.services.rag.embedder import EmbeddingService
from backend.services.rag.vector_store import VectorStore

logger = get_logger(__name__)


class RAGService:
    """Manages document chunking, vector indexing, semantic retrieval, and grounded Q&A."""

    def __init__(
        self,
        ingestion_service: DocumentIngestionService | None = None,
        chunker: TextChunker | None = None,
        embedder: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
        db_path=None,
    ) -> None:
        self.ingestion = ingestion_service or DocumentIngestionService(db_path=db_path)
        self.chunker = chunker or TextChunker()
        self.embedder = embedder or EmbeddingService()
        self.vector_store = vector_store or VectorStore()
        self.db_path = db_path or getattr(self.ingestion, "db_path", None)

    def index_document(self, project_id: str, document_id: str) -> DocumentModel:
        """
        Chunks the document text, calculates vector embeddings,
        upserts into ChromaDB, and updates SQLite metadata.
        """
        doc = self.ingestion.get_document(project_id, document_id)
        if doc.processing_status in ("failed", "ocr_required"):
            logger.warning(
                "Document %s cannot be indexed because status is '%s': %s",
                document_id,
                doc.processing_status,
                doc.error_message,
            )
            return doc

        if not doc.extracted_content.strip():
            self.ingestion.update_indexing_status(
                project_id,
                document_id,
                status="failed",
                chunk_count=0,
                error_message="Document contains no text to index.",
            )
            return self.ingestion.get_document(project_id, document_id)

        # Generate chunks
        chunks = self.chunker.chunk_text(
            text=doc.extracted_content,
            document_id=doc.id,
            project_id=project_id,
            filename=doc.original_filename,
        )

        if not chunks:
            self.ingestion.update_indexing_status(
                project_id,
                document_id,
                status="failed",
                chunk_count=0,
                error_message="Chunker produced 0 valid chunks.",
            )
            return self.ingestion.get_document(project_id, document_id)

        # Generate dense embeddings
        texts = [c.text for c in chunks]
        embeddings = self.embedder.embed_texts(texts)

        # Index in ChromaDB
        self.vector_store.upsert_chunks(chunks, embeddings)

        # Persist chunk records in SQLite
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            conn.execute(
                "DELETE FROM document_chunks WHERE document_id = ? AND project_id = ?",
                (document_id, project_id),
            )
            for c in chunks:
                preview = c.text[:200] + ("..." if len(c.text) > 200 else "")
                conn.execute(
                    """
                    INSERT INTO document_chunks (
                        id, document_id, project_id, chunk_index, page_number,
                        char_count, token_estimate, preview_text, metadata_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c.chunk_id,
                        c.document_id,
                        c.project_id,
                        c.chunk_index,
                        c.page_number,
                        c.char_count,
                        c.token_estimate,
                        preview,
                        json.dumps(c.metadata),
                        now,
                    ),
                )

        # Update document status to indexed
        updated_doc = self.ingestion.update_indexing_status(
            project_id,
            document_id,
            status="indexed",
            chunk_count=len(chunks),
            error_message=None,
        )
        logger.info(
            "Successfully indexed document %s (%d chunks) for project %s",
            document_id,
            len(chunks),
            project_id,
        )
        return updated_doc

    def delete_document_index(self, project_id: str, document_id: str) -> None:
        """Remove document vectors from ChromaDB and chunk metadata from SQLite."""
        self.vector_store.delete_document_vectors(document_id)
        with get_connection(self.db_path) as conn:
            conn.execute(
                "DELETE FROM document_chunks WHERE document_id = ? AND project_id = ?",
                (document_id, project_id),
            )

    def retrieve_context(
        self,
        project_id: str,
        query: str,
        top_k: int = 6,
        document_id: str | None = None,
    ) -> list[RetrievedChunk]:
        """Perform semantic vector retrieval strictly filtered by project_id."""
        query_vector = self.embedder.embed_query(query)
        return self.vector_store.query(
            query_embedding=query_vector,
            project_id=project_id,
            top_k=top_k,
            document_id=document_id,
        )

    def query(
        self,
        project_id: str,
        query: str,
        top_k: int = 6,
        document_id: str | None = None,
    ) -> RAGQueryResponse:
        """Execute semantic search and produce grounded answer with source citations."""
        self.ingestion.ensure_project_exists(project_id)
        retrieved_chunks = self.retrieve_context(
            project_id=project_id,
            query=query,
            top_k=top_k,
            document_id=document_id,
        )

        if not retrieved_chunks:
            return RAGQueryResponse(
                query=query,
                project_id=project_id,
                answer="Sufficient information was not found in the uploaded project documents to answer this question.",
                grounded=False,
                llm_configured=settings.is_gemini_configured(),
                sources=[],
                note="No matching document chunks found in knowledge base for this project.",
            )

        api_key = settings.get_gemini_api_key()
        if not api_key:
            # Fallback extractive grounded synthesis without hallucinatory generation
            lines = [
                "**Retrieved Grounded Evidence from Uploaded Documents:**\n",
            ]
            for i, chunk in enumerate(retrieved_chunks, start=1):
                page_info = f" (Page {chunk.page_number})" if chunk.page_number else ""
                lines.append(
                    f"**Source {i}: {chunk.filename}{page_info}** [Score: {chunk.similarity_score:.2f}]\n"
                    f"> {chunk.text}\n"
                )
            lines.append(
                "\n*(Note: Google Gemini API key is not configured in .env. To enable generative AI synthesis, provide GEMINI_API_KEY.)*"
            )
            return RAGQueryResponse(
                query=query,
                project_id=project_id,
                answer="\n".join(lines),
                grounded=True,
                llm_configured=False,
                sources=retrieved_chunks,
                note="Extractive grounded synthesis returned (GEMINI_API_KEY not configured).",
            )

        # Call Gemini with strict grounding instructions
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)

            context_blocks = []
            for i, chunk in enumerate(retrieved_chunks, start=1):
                page_info = f" (Page {chunk.page_number})" if chunk.page_number else ""
                source_label = f"{chunk.filename}{page_info}"
                context_blocks.append(
                    f"--- Source Reference [{i}]: {source_label} ---\n"
                    f"{wrap_untrusted_document_text(source_label, chunk.text)}"
                )
            context_str = "\n\n".join(context_blocks)

            system_instruction = (
                "You are the AI Project Intelligence & Risk Advisor conversational assistant. "
                "Answer the user's question STRICTLY based on the provided document excerpts. "
                "Never invent project deadlines, responsibilities, task statuses, or facts. "
                "If the uploaded excerpts do not contain enough information to answer, state clearly: "
                "'Sufficient information was not found in the uploaded project documents to answer this question.' "
                "Always cite your sources using the [Source Reference X: filename] notation."
            )

            user_prompt = (
                f"DOCUMENT EXCERPTS:\n{context_str}\n\n"
                f"QUESTION: {query}\n\n"
                "Please provide a clear, factual answer with source citations based only on the excerpts above."
            )

            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.1,
                ),
            )
            answer_text = response.text or "Sufficient information was not found in the uploaded project documents."
            return RAGQueryResponse(
                query=query,
                project_id=project_id,
                answer=answer_text,
                grounded=True,
                llm_configured=True,
                sources=retrieved_chunks,
            )
        except Exception as exc:
            logger.exception("Gemini API call failed during RAG query: %s", exc)
            return RAGQueryResponse(
                query=query,
                project_id=project_id,
                answer=(
                    f"Gemini API invocation error: {exc}. "
                    "Displaying retrieved grounded document excerpts below instead:\n\n"
                    + "\n\n".join(f"> **{c.filename}**: {c.text}" for c in retrieved_chunks)
                ),
                grounded=True,
                llm_configured=True,
                sources=retrieved_chunks,
                note=f"Gemini error: {exc}",
            )


_rag_singleton: RAGService | None = None


def get_shared_rag_service() -> RAGService:
    global _rag_singleton
    if _rag_singleton is None:
        _rag_singleton = RAGService()
    return _rag_singleton

