"""FastAPI router for Multi-Agent execution, scope, risks, blockers, and action items."""

import json
from fastapi import APIRouter, HTTPException
from backend.database.db import get_connection
from backend.models.entities import utc_now_iso
from backend.schemas.agents import (
    BlockerAgentOutput,
    OrchestratorResponse,
    RiskAgentOutput,
    ScopeAgentOutput,
)
from backend.schemas.insights import ActionItemUpdateRequest
from backend.services.agents.orchestrator import MultiAgentOrchestrator
from backend.services.rag.rag_service import get_shared_rag_service

router = APIRouter(prefix="/api/projects/{project_id}", tags=["Agents & Intelligence"])


def _get_orchestrator():
    rag = get_shared_rag_service()
    return MultiAgentOrchestrator(rag_service=rag)


@router.post("/agents/scope", response_model=ScopeAgentOutput)
def run_scope_agent(project_id: str) -> ScopeAgentOutput:
    """Run the Scope and Deliverables Extraction Agent."""
    orch = _get_orchestrator()
    try:
        return orch.run_scope_agent(project_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Scope Agent execution failed: {exc}")


@router.post("/agents/risks", response_model=RiskAgentOutput)
def run_risk_agent(project_id: str) -> RiskAgentOutput:
    """Run the Risk Detection and Delivery Forecasting Agent."""
    orch = _get_orchestrator()
    try:
        return orch.run_risk_agent(project_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Risk Agent execution failed: {exc}")


@router.post("/agents/blockers", response_model=BlockerAgentOutput)
def run_blocker_agent(project_id: str) -> BlockerAgentOutput:
    """Run the Blocker and Action Item Identification Agent."""
    orch = _get_orchestrator()
    try:
        return orch.run_blocker_agent(project_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Blocker Agent execution failed: {exc}")


@router.post("/agents/run-all", response_model=OrchestratorResponse)
def run_all_agents(project_id: str) -> OrchestratorResponse:
    """Run the complete Multi-Agent Orchestrator pipeline."""
    orch = _get_orchestrator()
    try:
        return orch.run_all(project_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Multi-Agent Orchestrator failed: {exc}")


@router.get("/scope")
def get_saved_scope(project_id: str) -> dict:
    """Retrieve saved scope and milestones from SQLite."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM project_scope WHERE project_id = ?", (project_id,)).fetchone()
        ms_rows = conn.execute("SELECT * FROM project_milestones WHERE project_id = ?", (project_id,)).fetchall()
        if not row and not ms_rows:
            return {"project_name": "", "objectives": [], "scope": [], "milestones": [], "deliverables": []}

        return {
            "project_name": row["extracted_project_name"] if row else "",
            "objectives": json.loads(row["objectives_json"]) if row and row["objectives_json"] else [],
            "scope": json.loads(row["scope_json"]) if row and row["scope_json"] else [],
            "deliverables": json.loads(row["deliverables_json"]) if row and row["deliverables_json"] else [],
            "responsibilities": json.loads(row["responsibilities_json"]) if row and row["responsibilities_json"] else [],
            "milestones": [dict(m) for m in ms_rows],
        }


@router.get("/risks")
def get_saved_risks(project_id: str) -> list[dict]:
    """Retrieve saved risks from SQLite."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM risks WHERE project_id = ? ORDER BY severity ASC",
            (project_id,),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["evidence"] = json.loads(r["evidence_json"]) if r["evidence_json"] else []
            d["affected_milestones"] = json.loads(r["affected_milestones_json"]) if r["affected_milestones_json"] else []
            result.append(d)
        return result


@router.get("/blockers")
def get_saved_blockers(project_id: str) -> list[dict]:
    """Retrieve saved blockers and pending decisions from SQLite."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM blockers WHERE project_id = ? ORDER BY created_at DESC",
            (project_id,),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["evidence"] = json.loads(r["evidence_json"]) if r["evidence_json"] else []
            result.append(d)
        return result


@router.get("/action-items")
def get_saved_action_items(project_id: str) -> list[dict]:
    """Retrieve saved action items from SQLite."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM action_items WHERE project_id = ? ORDER BY updated_at DESC",
            (project_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@router.patch("/action-items/{task_id}")
def update_action_item_status(project_id: str, task_id: str, payload: ActionItemUpdateRequest) -> dict:
    """Allow user to update action item status."""
    now = utc_now_iso()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM action_items WHERE project_id = ? AND (task_code = ? OR id = ?)",
            (project_id, task_id, task_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Action item '{task_id}' not found.")

        conn.execute(
            "UPDATE action_items SET status = ?, updated_at = ? WHERE id = ?",
            (payload.status, now, row["id"]),
        )
        updated = conn.execute("SELECT * FROM action_items WHERE id = ?", (row["id"],)).fetchone()
        return dict(updated)
