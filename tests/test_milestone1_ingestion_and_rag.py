"""Comprehensive automated tests for Milestone 1: Document Ingestion and RAG Pipeline."""

import os
import shutil
import tempfile
import pytest
from pathlib import Path

from backend.core.security import FileValidationError, sanitize_filename, validate_file_extension
from backend.database.db import get_connection, init_db
from backend.models.entities import ExtractedPage
from backend.services.document_processor.csv_processor import CSVProcessor
from backend.services.document_processor.docx_processor import DOCXProcessor
from backend.services.document_processor.pdf_processor import PDFProcessor
from backend.services.document_processor.service import DocumentIngestionService
from backend.services.document_processor.txt_processor import TXTProcessor
from backend.services.rag.chunker import TextChunker
from backend.services.rag.embedder import EmbeddingService
from backend.services.rag.rag_service import RAGService
from backend.services.rag.vector_store import VectorStore


@pytest.fixture(scope="module")
def test_env():
    """Create isolated temporary test database and ChromaDB storage directory."""
    temp_dir = Path(tempfile.mkdtemp(prefix="test_proj_intel_"))
    db_path = temp_dir / "test.db"
    chroma_dir = temp_dir / "chroma"
    chroma_dir.mkdir(parents=True, exist_ok=True)

    init_db(db_path)

    # Insert test project
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO projects (id, name, description, created_at, updated_at) "
            "VALUES ('proj_test_alpha', 'Alpha Test Project', 'Test Desc', '2026-07-01T00:00:00', '2026-07-01T00:00:00')"
        )
        conn.execute(
            "INSERT INTO projects (id, name, description, created_at, updated_at) "
            "VALUES ('proj_test_beta', 'Beta Test Project', 'Isolation Test', '2026-07-01T00:00:00', '2026-07-01T00:00:00')"
        )

    yield {
        "temp_dir": temp_dir,
        "db_path": db_path,
        "chroma_dir": chroma_dir,
    }

    shutil.rmtree(temp_dir, ignore_errors=True)


# --- 1. Document Processors Unit Tests ---

def test_txt_processor_valid(tmp_path):
    txt_file = tmp_path / "valid.txt"
    txt_file.write_text("Project Title: AI Advisor\nGoal: Eliminate project risks.", encoding="utf-8")
    proc = TXTProcessor()
    res = proc.extract(txt_file)
    assert res.status == "extracted"
    assert "AI Advisor" in res.content
    assert res.page_count == 1
    assert len(res.pages) == 1


def test_txt_processor_empty(tmp_path):
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("   \n\t  ", encoding="utf-8")
    proc = TXTProcessor()
    res = proc.extract(empty_file)
    assert res.status == "failed"
    assert "whitespace" in (res.error_message or "").lower()


def test_csv_processor_valid(tmp_path):
    csv_file = tmp_path / "tasks.csv"
    csv_file.write_text("TaskID,Description,Owner,Status\nT1,Fix UI,Keshav,Done\nT2,Setup RAG,Keshav,Pending\n", encoding="utf-8")
    proc = CSVProcessor()
    res = proc.extract(csv_file)
    assert res.status == "extracted"
    assert "T1: Fix UI" in res.content or "Fix UI" in res.content
    assert "Row 1" in res.content
    assert res.metadata["row_count"] == 2


def test_csv_processor_empty(tmp_path):
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text("Col1,Col2\n,\n,\n", encoding="utf-8")
    proc = CSVProcessor()
    res = proc.extract(csv_file)
    assert res.status == "failed"


def test_pdf_processor_valid():
    sample_pdf = Path("sample_documents/Project_Charter_and_SRS.pdf")
    assert sample_pdf.exists(), "Sample PDF must exist"
    proc = PDFProcessor()
    res = proc.extract(sample_pdf)
    assert res.status == "extracted"
    assert res.page_count >= 2
    assert "AI PROJECT INTELLIGENCE" in res.content


def test_pdf_processor_corrupted(tmp_path):
    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"%PDF-1.4\nCorrupted binary noise without xref or trailer\x00\xff")
    proc = PDFProcessor()
    res = proc.extract(bad_pdf)
    assert res.status == "failed"


def test_docx_processor_valid():
    sample_docx = Path("sample_documents/Sprint_Meeting_Notes.docx")
    assert sample_docx.exists(), "Sample DOCX must exist"
    proc = DOCXProcessor()
    res = proc.extract(sample_docx)
    assert res.status == "extracted"
    assert "Sprint Planning" in res.content
    assert "[Table 1]" in res.content


# --- 2. Security and Validation Tests ---

def test_file_extension_validation():
    assert validate_file_extension("specs.PDF") == ".pdf"
    assert validate_file_extension("notes.docx") == ".docx"
    assert validate_file_extension("data.csv") == ".csv"
    assert validate_file_extension("log.txt") == ".txt"

    with pytest.raises(FileValidationError):
        validate_file_extension("script.py")

    with pytest.raises(FileValidationError):
        validate_file_extension("virus.exe")


def test_filename_sanitization():
    assert sanitize_filename("../../../etc/passwd.txt") == "passwd.txt"
    assert sanitize_filename("my project @ # $ doc!.pdf") == "my_project_doc_.pdf"


# --- 3. Text Chunking Tests ---

def test_text_chunker():
    chunker = TextChunker(chunk_size=150, chunk_overlap=30)
    long_text = (
        "Software development teams frequently struggle with incomplete planning and missed deadlines. "
        "Project information is usually distributed across proposals, SRS, meeting notes, and sprint updates. "
        "Reading all these documents manually is time-consuming and prone to human oversight. "
        "Therefore, an automated project intelligence advisor helps identify risks early."
    )
    chunks = chunker.chunk_text(
        text=long_text,
        document_id="doc_123",
        project_id="proj_test_alpha",
        filename="srs.txt",
        page_number=1,
    )
    assert len(chunks) > 1
    for i, c in enumerate(chunks):
        assert c.document_id == "doc_123"
        assert c.chunk_index == i
        assert c.page_number == 1
        assert len(c.text) > 0


# --- 4. Embedding and Vector Store Tests ---

def test_embedding_service():
    embedder = EmbeddingService()
    vecs = embedder.embed_texts(["Sprint 1 completed on time.", "Technical debt in code editor."])
    assert len(vecs) == 2
    assert len(vecs[0]) == 384  # all-MiniLM-L6-v2 dimension is 384

    q_vec = embedder.embed_query("What happened in Sprint 1?")
    assert len(q_vec) == 384


def test_vector_store_indexing_and_project_isolation(test_env):
    vector_store = VectorStore(persist_dir=test_env["chroma_dir"])
    embedder = EmbeddingService()

    # Index chunks for Project Alpha
    alpha_chunks = [
        TextChunker().chunk_text(
            text="Project Alpha is building a self-driving drone with lidar sensor integration.",
            document_id="doc_alpha_1",
            project_id="proj_test_alpha",
            filename="drone_specs.txt",
        )[0]
    ]
    alpha_vecs = embedder.embed_texts([c.text for c in alpha_chunks])
    vector_store.upsert_chunks(alpha_chunks, alpha_vecs)

    # Index chunks for Project Beta
    beta_chunks = [
        TextChunker().chunk_text(
            text="Project Beta is designing an oncology patient trial tracking portal.",
            document_id="doc_beta_1",
            project_id="proj_test_beta",
            filename="oncology_portal.txt",
        )[0]
    ]
    beta_vecs = embedder.embed_texts([c.text for c in beta_chunks])
    vector_store.upsert_chunks(beta_chunks, beta_vecs)

    # Query scoped to Project Alpha
    q_vec = embedder.embed_query("sensor lidar drone")
    alpha_results = vector_store.query(
        query_embedding=q_vec,
        project_id="proj_test_alpha",
        top_k=5,
    )
    assert len(alpha_results) >= 1
    assert all(r.project_id == "proj_test_alpha" for r in alpha_results)
    assert "drone" in alpha_results[0].text.lower()

    # Beta query should never return Alpha's drone documents
    beta_results = vector_store.query(
        query_embedding=q_vec,
        project_id="proj_test_beta",
        top_k=5,
    )
    for r in beta_results:
        assert r.project_id == "proj_test_beta"
        assert "drone" not in r.text.lower()


# --- 5. End-to-End RAG Pipeline Ingestion & Retrieval ---

def test_end_to_end_ingestion_and_rag(test_env):
    vector_store = VectorStore(persist_dir=test_env["chroma_dir"])
    embedder = EmbeddingService()
    ingestion_service = DocumentIngestionService(db_path=test_env["db_path"])
    rag_service = RAGService(
        ingestion_service=ingestion_service,
        vector_store=vector_store,
        embedder=embedder,
        db_path=test_env["db_path"],
    )

    # Read the generated sample PDF
    pdf_bytes = Path("sample_documents/Project_Charter_and_SRS.pdf").read_bytes()
    doc, extraction, dup = rag_service.ingestion.ingest_upload(
        project_id="proj_test_alpha",
        original_filename="Project_Charter_and_SRS.pdf",
        content=pdf_bytes,
    )
    assert doc.processing_status == "extracted"
    assert dup is False

    # Index in vector store
    indexed_doc = rag_service.index_document("proj_test_alpha", doc.id)
    assert indexed_doc.processing_status == "indexed"
    assert indexed_doc.chunk_count > 0

    # Query RAG
    res = rag_service.query(
        project_id="proj_test_alpha",
        query="What are the key project milestones and deliverables?",
        top_k=3,
    )
    assert res.grounded is True
    assert len(res.sources) > 0
    assert any("milestone" in s.text.lower() or "deliverable" in s.text.lower() for s in res.sources)
    assert res.sources[0].filename == "Project_Charter_and_SRS.pdf"


def test_persistence_after_restart(tmp_path):
    """Verify that vector database and metadata persist across simulated application restarts."""
    db_path = tmp_path / "persist_test.db"
    chroma_dir = tmp_path / "persist_chroma"
    chroma_dir.mkdir(parents=True, exist_ok=True)

    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO projects (id, name, description, created_at, updated_at) "
            "VALUES ('proj_restart', 'Restart Project', 'Persistence Test', '2026-07-01T00:00:00', '2026-07-01T00:00:00')"
        )

    embedder = EmbeddingService()

    # --- Session 1: Ingest and index ---
    store_session1 = VectorStore(persist_dir=chroma_dir)
    rag_session1 = RAGService(
        ingestion_service=DocumentIngestionService(db_path=db_path),
        embedder=embedder,
        vector_store=store_session1,
        db_path=db_path,
    )

    doc, _, _ = rag_session1.ingestion.ingest_upload(
        project_id="proj_restart",
        original_filename="notes.txt",
        content=b"Milestone 1 persistence test: ChromaDB retains embeddings across application restarts.",
    )
    rag_session1.index_document("proj_restart", doc.id)

    # Simulate application restart: Delete session objects
    del rag_session1
    del store_session1

    # --- Session 2: Fresh instances pointing to the same disk directories ---
    store_session2 = VectorStore(persist_dir=chroma_dir)
    rag_session2 = RAGService(
        ingestion_service=DocumentIngestionService(db_path=db_path),
        embedder=embedder,
        vector_store=store_session2,
        db_path=db_path,
    )

    docs_after_restart = rag_session2.ingestion.list_documents("proj_restart")
    assert len(docs_after_restart) == 1
    assert docs_after_restart[0].processing_status == "indexed"
    assert docs_after_restart[0].chunk_count > 0

    results_after_restart = rag_session2.retrieve_context(
        project_id="proj_restart",
        query="persistence across restarts",
        top_k=2,
    )
    assert len(results_after_restart) >= 1
    assert "persistence test" in results_after_restart[0].text.lower()

