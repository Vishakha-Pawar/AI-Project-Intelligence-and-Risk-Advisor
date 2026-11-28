"""FastAPI router for Dashboard Insights, Health Scoring, Chat, and Documentation Generation."""

import json
from fastapi import APIRouter, HTTPException
from backend.core.config import settings
from backend.database.db import get_connection
from backend.schemas.agents import DocumentationGenerateRequest, GeneratedDocumentResponse
from backend.schemas.insights import (
    ChatReplyResponse,
    ChatRequest,
    DashboardInsightsResponse,
    ProjectHealthResponse,
)
from backend.services.agents.documentation_agent import DocumentationAgent
from backend.services.chat.chat_service import ConversationalAssistantService
from backend.services.health.health_scoring import HealthScoringService
from backend.services.rag.rag_service import get_shared_rag_service

router = APIRouter(prefix="/api/projects/{project_id}", tags=["Insights, Health & Assistant"])

health_service = HealthScoringService()


def _get_doc_agent():
    rag = get_shared_rag_service()
    return DocumentationAgent(rag_service=rag)


def _get_chat_service():
    rag = get_shared_rag_service()
    return ConversationalAssistantService(rag_service=rag)


@router.get("/health", response_model=ProjectHealthResponse)
def get_project_health(project_id: str) -> ProjectHealthResponse:
    """Calculate and return transparent 5-dimension project health score."""
    return health_service.calculate_health(project_id)


@router.get("/insights", response_model=DashboardInsightsResponse)
def get_dashboard_insights(project_id: str) -> DashboardInsightsResponse:
    """Aggregate project intelligence metrics for the SaaS dashboard."""
    with get_connection() as conn:
        proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

        # Document stats
        total_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE project_id = ?", (project_id,)).fetchone()[0]
        proc_docs = conn.execute(
            "SELECT COUNT(*) FROM documents WHERE project_id = ? AND processing_status IN ('extracted', 'indexed')",
            (project_id,),
        ).fetchone()[0]
        total_chunks = conn.execute("SELECT COUNT(*) FROM document_chunks WHERE project_id = ?", (project_id,)).fetchone()[0]

        # Risks
        risk_rows = conn.execute("SELECT * FROM risks WHERE project_id = ?", (project_id,)).fetchall()
        total_risks = len(risk_rows)
        high_pri_risks = sum(1 for r in risk_rows if r["severity"].lower() in ("critical", "high"))

        risk_by_sev: dict[str, int] = {}
        risk_by_cat: dict[str, int] = {}
        for r in risk_rows:
            s = r["severity"].capitalize()
            c = r["category"]
            risk_by_sev[s] = risk_by_sev.get(s, 0) + 1
            risk_by_cat[c] = risk_by_cat.get(c, 0) + 1

        # Blockers & Decisions
        blk_rows = conn.execute("SELECT * FROM blockers WHERE project_id = ?", (project_id,)).fetchall()
        total_blockers = sum(1 for b in blk_rows if b["item_type"] == "blocker")
        pending_dec = [b["description"] for b in blk_rows if b["item_type"] == "pending_decision"]

        # Tasks / Action items
        act_rows = conn.execute("SELECT * FROM action_items WHERE project_id = ?", (project_id,)).fetchall()
        completed_tasks = sum(1 for a in act_rows if a["status"].lower() in ("completed", "done", "closed", "3- completed"))
        pending_tasks = len(act_rows) - completed_tasks

        task_status_counts: dict[str, int] = {}
        for a in act_rows:
            st = a["status"] or "unknown"
            task_status_counts[st] = task_status_counts.get(st, 0) + 1

        # Milestones
        ms_rows = conn.execute("SELECT * FROM project_milestones WHERE project_id = ?", (project_id,)).fetchall()
        total_ms = len(ms_rows)
        completed_ms = sum(1 for m in ms_rows if m["status"].lower() in ("completed", "done", "closed"))

        # Scope
        scope_row = conn.execute("SELECT * FROM project_scope WHERE project_id = ?", (project_id,)).fetchone()
        scope_dict = None
        if scope_row:
            scope_dict = {
                "project_name": scope_row["extracted_project_name"],
                "objectives": json.loads(scope_row["objectives_json"]) if scope_row["objectives_json"] else [],
                "scope": json.loads(scope_row["scope_json"]) if scope_row["scope_json"] else [],
                "deliverables": json.loads(scope_row["deliverables_json"]) if scope_row["deliverables_json"] else [],
            }

        # Recent activities from agent execution history & uploads
        exec_rows = conn.execute(
            """
            SELECT agent_name AS title, status, completed_at AS timestamp, summary AS details
            FROM agent_executions
            WHERE project_id = ?
            ORDER BY completed_at DESC
            LIMIT 6
            """,
            (project_id,),
        ).fetchall()
        recent_acts = [dict(r) for r in exec_rows]

    health_resp = health_service.calculate_health(project_id)

    delivery_forecast = {}
    if risk_rows and risk_rows[0]["delivery_forecast_json"]:
        try:
            delivery_forecast = json.loads(risk_rows[0]["delivery_forecast_json"])
        except Exception:
            delivery_forecast = {}

    return DashboardInsightsResponse(
        project_id=project_id,
        project_name=proj["name"],
        llm_configured=settings.is_gemini_configured(),
        total_documents=total_docs,
        processed_documents=proc_docs,
        total_chunks=total_chunks,
        total_risks=total_risks,
        high_priority_risks=high_pri_risks,
        total_blockers=total_blockers,
        pending_decisions_count=len(pending_dec),
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        total_milestones=total_ms,
        completed_milestones=completed_ms,
        health=health_resp,
        risk_by_severity=risk_by_sev,
        risk_by_category=risk_by_cat,
        task_status_counts=task_status_counts,
        recent_activities=recent_acts,
        scope=scope_dict,
        milestones=[dict(m) for m in ms_rows],
        risks=[dict(r) for r in risk_rows],
        blockers=[dict(b) for b in blk_rows if b["item_type"] == "blocker"],
        pending_decisions=pending_dec,
        action_items=[dict(a) for a in act_rows],
        delivery_forecast=delivery_forecast,
    )


@router.post("/documentation", response_model=GeneratedDocumentResponse)
def generate_documentation(project_id: str, payload: DocumentationGenerateRequest) -> GeneratedDocumentResponse:
    """Generate formal project documentation (User stories, Risk register, Action item report, Summaries)."""
    agent = _get_doc_agent()
    try:
        return agent.generate(project_id, payload.doc_type)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Documentation generation failed: {exc}")


@router.get("/documentation", response_model=list[GeneratedDocumentResponse])
def list_generated_documentation(project_id: str) -> list[GeneratedDocumentResponse]:
    """List previously generated documents for a project."""
    agent = _get_doc_agent()
    return agent.list_documents(project_id)


@router.post("/chat", response_model=ChatReplyResponse)
def chat_with_assistant(project_id: str, payload: ChatRequest) -> ChatReplyResponse:
    """Ask natural language questions grounded strictly in uploaded project documents."""
    chat_svc = _get_chat_service()
    try:
        return chat_svc.chat(project_id, payload.message, top_k=payload.top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Assistant chat failed: {exc}")


@router.get("/chat/history")
def get_chat_history(project_id: str) -> list[dict]:
    """Retrieve chat history for a project."""
    chat_svc = _get_chat_service()
    history = chat_svc.get_history(project_id)
    return [h.model_dump() for h in history]


@router.delete("/chat/history", status_code=204)
def clear_chat_history(project_id: str) -> None:
    """Clear chat conversation history for a project."""
    chat_svc = _get_chat_service()
    chat_svc.clear_history(project_id)
