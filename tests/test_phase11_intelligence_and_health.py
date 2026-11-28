"""Integration tests for Phase 11: Health Scoring, Chat Assistant, and Documentation Generation."""

import shutil
import tempfile
from pathlib import Path
import pytest

from backend.database.db import get_connection, init_db
from backend.services.agents.documentation_agent import DocumentationAgent
from backend.services.chat.chat_service import ConversationalAssistantService
from backend.services.document_processor.service import DocumentIngestionService
from backend.services.health.health_scoring import HealthScoringService
from backend.services.rag.embedder import EmbeddingService
from backend.services.rag.rag_service import RAGService
from backend.services.rag.vector_store import VectorStore


@pytest.fixture(scope="module")
def full_system_env():
    temp_dir = Path(tempfile.mkdtemp(prefix="test_phase11_"))
    db_path = temp_dir / "phase11.db"
    chroma_dir = temp_dir / "chroma"
    chroma_dir.mkdir(parents=True, exist_ok=True)

    init_db(db_path)
    pid = "proj_p11_test"
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO projects (id, name, description, created_at, updated_at) "
            "VALUES (?, 'Phase 11 Project', 'Integration testing', '2026-07-01T00:00:00', '2026-07-01T00:00:00')",
            (pid,),
        )

    ingestion = DocumentIngestionService(db_path=db_path)
    embedder = EmbeddingService()
    vector_store = VectorStore(persist_dir=chroma_dir)
    rag = RAGService(
        ingestion_service=ingestion,
        embedder=embedder,
        vector_store=vector_store,
        db_path=db_path,
    )

    # Ingest sample files
    sample_files = [
        "Project_Charter_and_SRS.pdf",
        "Sprint_Meeting_Notes.docx",
        "Sprint_Tasks_Backlog.csv",
        "Defect_Log.csv",
    ]
    for sf in sample_files:
        fp = Path("sample_documents") / sf
        if fp.exists():
            doc, _, _ = ingestion.ingest_upload(pid, sf, fp.read_bytes())
            rag.index_document(pid, doc.id)

    # Insert sample entities for health calculation
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO project_milestones (id, project_id, name, deadline, status, source, created_at) "
            "VALUES ('m1', ?, 'Milestone 1', 'Week 2', 'completed', 'SRS', '2026-07-01T00:00:00')",
            (pid,),
        )
        conn.execute(
            "INSERT INTO action_items (id, project_id, task_code, description, assigned_to, deadline, status, source, updated_at) "
            "VALUES ('a1', ?, 'T-01', 'Build Ingestion', 'Keshav', 'Day 10', 'completed', 'Tasks.csv', '2026-07-01T00:00:00')",
            (pid,),
        )
        conn.execute(
            "INSERT INTO risks (id, project_id, risk_code, title, category, severity, description, evidence_json, potential_impact, affected_milestones_json, recommendation, confidence, delivery_forecast_json, created_at) "
            "VALUES ('r1', ?, 'RISK-01', 'Vector dependency', 'Dependency Risk', 'High', 'Vector store check', '[\"SRS\"]', 'Delay', '[]', 'Test early', 'high', '{}', '2026-07-01T00:00:00')",
            (pid,),
        )

    yield {
        "project_id": pid,
        "db_path": db_path,
        "rag": rag,
    }

    shutil.rmtree(temp_dir, ignore_errors=True)


def test_health_scoring_service(full_system_env):
    pid = full_system_env["project_id"]
    db_path = full_system_env["db_path"]

    svc = HealthScoringService(db_path=db_path)
    res = svc.calculate_health(pid)

    assert res.project_id == pid
    assert res.sufficient_data is True
    assert res.overall_score is not None
    assert 0 <= res.overall_score <= 100
    assert len(res.dimensions) == 5
    dim_names = [d.name for d in res.dimensions]
    assert "Schedule Health" in dim_names
    assert "Risk Exposure" in dim_names
    assert "Blocker Impact" in dim_names


def test_documentation_agent(full_system_env):
    pid = full_system_env["project_id"]
    rag = full_system_env["rag"]
    db_path = full_system_env["db_path"]

    doc_agent = DocumentationAgent(rag_service=rag, db_path=db_path)

    # Generate user stories
    us_doc = doc_agent.generate(pid, "user_stories")
    assert us_doc.project_id == pid
    assert "User Stories" in us_doc.title
    assert "Acceptance Criteria" in us_doc.content_markdown

    # Generate risk register
    rr_doc = doc_agent.generate(pid, "risk_register")
    assert "Risk Register" in rr_doc.title
    assert "RISK-" in rr_doc.content_markdown

    # List generated docs
    listing = doc_agent.list_documents(pid)
    assert len(listing) >= 2


def test_chat_assistant_service(full_system_env):
    pid = full_system_env["project_id"]
    rag = full_system_env["rag"]
    db_path = full_system_env["db_path"]

    chat_svc = ConversationalAssistantService(rag_service=rag, db_path=db_path)

    # Grounded query
    reply = chat_svc.chat(pid, "What are the project deliverables and milestones?", top_k=3)
    assert reply.grounded is True
    assert len(reply.sources) > 0
    assert reply.reply != ""

    # Check history persistence
    hist = chat_svc.get_history(pid)
    assert len(hist) >= 2  # user message and assistant reply
    assert hist[0].role == "user"
    assert hist[1].role == "assistant"

    # Test clearing history
    chat_svc.clear_history(pid)
    hist_after = chat_svc.get_history(pid)
    assert len(hist_after) == 0
