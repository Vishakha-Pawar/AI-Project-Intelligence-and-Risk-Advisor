"""Comprehensive automated tests for Milestone 2: Multi-Agent Intelligence System."""

import shutil
import tempfile
from pathlib import Path
import pytest

from backend.database.db import get_connection, init_db
from backend.schemas.rag import RetrievedChunk
from backend.services.agents.blocker_agent import BlockerAgent
from backend.services.agents.orchestrator import MultiAgentOrchestrator
from backend.services.agents.risk_agent import RiskAgent
from backend.services.agents.scope_agent import ScopeAgent
from backend.services.document_processor.service import DocumentIngestionService
from backend.services.rag.embedder import EmbeddingService
from backend.services.rag.rag_service import RAGService
from backend.services.rag.vector_store import VectorStore


@pytest.fixture(scope="module")
def agent_test_env():
    temp_dir = Path(tempfile.mkdtemp(prefix="test_agents_"))
    db_path = temp_dir / "agents_test.db"
    chroma_dir = temp_dir / "chroma"
    chroma_dir.mkdir(parents=True, exist_ok=True)

    init_db(db_path)

    project_id = "proj_agents_test"
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO projects (id, name, description, created_at, updated_at) "
            "VALUES (?, 'Agent Validation Project', 'Testing Multi-Agent Intelligence', '2026-07-01T00:00:00', '2026-07-01T00:00:00')",
            (project_id,),
        )

    # Ingest the real sample documents generated into this test project
    ingestion = DocumentIngestionService(db_path=db_path)
    embedder = EmbeddingService()
    vector_store = VectorStore(persist_dir=chroma_dir)
    rag_service = RAGService(
        ingestion_service=ingestion,
        embedder=embedder,
        vector_store=vector_store,
        db_path=db_path,
    )

    sample_files = [
        "Project_Charter_and_SRS.pdf",
        "Sprint_Meeting_Notes.docx",
        "Sprint_Tasks_Backlog.csv",
        "Defect_Log.csv",
        "Project_Status_and_Impediments.txt",
    ]
    for filename in sample_files:
        fpath = Path("sample_documents") / filename
        if fpath.exists():
            doc, _, _ = ingestion.ingest_upload(project_id, filename, fpath.read_bytes())
            rag_service.index_document(project_id, doc.id)

    yield {
        "project_id": project_id,
        "db_path": db_path,
        "chroma_dir": chroma_dir,
        "rag_service": rag_service,
    }

    shutil.rmtree(temp_dir, ignore_errors=True)


# --- 1. Scope and Deliverable Extraction Agent Tests ---

def test_scope_agent_extraction(agent_test_env):
    rag: RAGService = agent_test_env["rag_service"]
    proj_id = agent_test_env["project_id"]

    chunks = rag.retrieve_context(
        project_id=proj_id,
        query="project objectives scope deliverables milestones deadlines responsibilities charter",
        top_k=8,
    )
    assert len(chunks) > 0

    agent = ScopeAgent(db_path=agent_test_env["db_path"])
    output = agent.run(proj_id, chunks)

    # Validate schema fields
    assert output.project_name != ""
    assert len(output.objectives) > 0
    assert len(output.scope) > 0
    assert len(output.milestones) > 0
    assert len(output.deliverables) > 0

    # Validate grounding: every milestone must have source reference
    for ms in output.milestones:
        assert ms.name != ""
        assert ms.source != "", "Milestone must preserve document source lineage"

    # Validate database persistence
    with get_connection(agent_test_env["db_path"]) as conn:
        scope_row = conn.execute("SELECT * FROM project_scope WHERE project_id = ?", (proj_id,)).fetchone()
        assert scope_row is not None
        assert scope_row["extracted_project_name"] != ""

        ms_rows = conn.execute("SELECT * FROM project_milestones WHERE project_id = ?", (proj_id,)).fetchall()
        assert len(ms_rows) > 0


# --- 2. Risk Detection and Delivery Forecasting Agent Tests ---

def test_risk_agent_extraction(agent_test_env):
    rag: RAGService = agent_test_env["rag_service"]
    proj_id = agent_test_env["project_id"]

    chunks = rag.retrieve_context(
        project_id=proj_id,
        query="schedule risks delays defects technical debt dependency gaps delivery challenges impediments",
        top_k=8,
    )
    assert len(chunks) > 0

    agent = RiskAgent(db_path=agent_test_env["db_path"])
    output = agent.run(proj_id, chunks)

    # Validate risks
    assert len(output.risks) > 0
    valid_categories = {
        "Schedule Risk", "Dependency Risk", "Resource Risk",
        "Technical Risk", "Delivery Risk", "Documentation Risk"
    }
    for r in output.risks:
        assert r.risk_id.startswith("RISK-")
        assert r.category in valid_categories
        assert r.severity in ("Critical", "High", "Medium", "Low")
        assert len(r.evidence) > 0, "Risks must be grounded with evidence"
        assert r.recommendation != ""

    # Validate delivery forecast
    forecast = output.delivery_forecast
    assert forecast.forecast_confidence in ("high", "medium", "low", "insufficient_evidence")

    # Validate database persistence
    with get_connection(agent_test_env["db_path"]) as conn:
        risk_rows = conn.execute("SELECT * FROM risks WHERE project_id = ?", (proj_id,)).fetchall()
        assert len(risk_rows) > 0


# --- 3. Blocker and Action Item Identification Agent Tests ---

def test_blocker_agent_extraction(agent_test_env):
    rag: RAGService = agent_test_env["rag_service"]
    proj_id = agent_test_env["project_id"]

    chunks = rag.retrieve_context(
        project_id=proj_id,
        query="unresolved blockers impediments pending decisions assigned action items tasks deadlines owners",
        top_k=8,
    )
    assert len(chunks) > 0

    agent = BlockerAgent(db_path=agent_test_env["db_path"])
    output = agent.run(proj_id, chunks)

    # Validate blockers
    assert len(output.blockers) > 0
    for b in output.blockers:
        assert b.blocker_id.startswith("BLK-")
        assert b.description != ""
        assert len(b.evidence) > 0

    # Validate pending decisions
    assert len(output.pending_decisions) > 0

    # Validate action items
    assert len(output.action_items) > 0
    # Rule: Missing deadlines must remain None / null, not fabricated
    has_unassigned_or_no_deadline = any(
        a.deadline is None or a.assigned_to is None for a in output.action_items
    )
    assert has_unassigned_or_no_deadline, "Unspecified deadlines/owners must not be fabricated"

    # Validate database persistence
    with get_connection(agent_test_env["db_path"]) as conn:
        blk_rows = conn.execute("SELECT * FROM blockers WHERE project_id = ?", (proj_id,)).fetchall()
        assert len(blk_rows) > 0

        act_rows = conn.execute("SELECT * FROM action_items WHERE project_id = ?", (proj_id,)).fetchall()
        assert len(act_rows) > 0


# --- 4. Central Multi-Agent Orchestrator Tests ---

def test_multi_agent_orchestrator_run_all(agent_test_env):
    rag: RAGService = agent_test_env["rag_service"]
    proj_id = agent_test_env["project_id"]

    orchestrator = MultiAgentOrchestrator(rag_service=rag)
    report = orchestrator.run_all(proj_id)

    assert report.project_id == proj_id
    assert report.overall_status in ("success", "partial_failure")
    assert len(report.executions) == 3
    assert all(e.status == "success" for e in report.executions)

    assert report.scope is not None
    assert report.risks is not None
    assert report.blockers is not None

    # Check execution audit history in SQLite
    with get_connection(agent_test_env["db_path"]) as conn:
        exec_rows = conn.execute(
            "SELECT * FROM agent_executions WHERE project_id = ? ORDER BY started_at ASC",
            (proj_id,),
        ).fetchall()
        assert len(exec_rows) >= 3
        agent_names = [r["agent_name"] for r in exec_rows]
        assert "Scope & Deliverables Agent" in agent_names
        assert "Risk Detection & Delivery Forecasting Agent" in agent_names
        assert "Blocker & Action Item Identification Agent" in agent_names
