"""FastAPI REST API router direct integration tests for Milestone 1."""

from backend.api import documents, projects, rag
from backend.main import health_check, root
from backend.schemas.project import ProjectCreate
from backend.schemas.rag import RAGQueryRequest


def test_health_and_root_endpoints():
    h = health_check()
    assert h["status"] == "healthy"
    assert h["database"] == "sqlite_ready"
    assert h["vector_store"] == "chromadb_ready"

    r = root()
    assert "Milestone 1" in r["milestone"]
    assert r["status"] == "online"


def test_project_router_crud():
    # 1. Create project
    created = projects.create_project(
        ProjectCreate(name="Router Test Project", description="Direct router testing")
    )
    assert created.id.startswith("proj_")
    assert created.name == "Router Test Project"

    # 2. List projects
    listing = projects.list_projects()
    assert any(p.id == created.id for p in listing.projects)

    # 3. Get project
    fetched = projects.get_project(created.id)
    assert fetched.id == created.id
    assert fetched.name == created.name


def test_rag_and_stats_router():
    # Create project for stats test
    created = projects.create_project(
        ProjectCreate(name="Stats Test Project", description="Testing stats & query routers")
    )
    pid = created.id

    # Stats initially empty
    stats = rag.get_project_stats(pid)
    assert stats["project_id"] == pid
    assert stats["total_documents"] == 0
    assert stats["total_chunks"] == 0

    # Query with empty docs
    query_res = rag.query_retrieval(pid, RAGQueryRequest(query="project objectives", top_k=3))
    assert query_res["project_id"] == pid
    assert query_res["total_retrieved"] == 0
    assert query_res["chunks"] == []
