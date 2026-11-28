"""Central Multi-Agent Orchestrator."""

import uuid
from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.database.db import get_connection
from backend.models.entities import utc_now_iso
from backend.schemas.agents import (
    AgentExecutionSummary,
    BlockerAgentOutput,
    OrchestratorResponse,
    RiskAgentOutput,
    ScopeAgentOutput,
)
from backend.services.agents.blocker_agent import BlockerAgent
from backend.services.agents.risk_agent import RiskAgent
from backend.services.agents.scope_agent import ScopeAgent
from backend.services.document_processor.service import DocumentIngestionService
from backend.services.rag.rag_service import RAGService

logger = get_logger(__name__)


class MultiAgentOrchestrator:
    """Orchestrates independent execution of Scope, Risk, and Blocker agents."""

    def __init__(
        self,
        rag_service: RAGService | None = None,
        scope_agent: ScopeAgent | None = None,
        risk_agent: RiskAgent | None = None,
        blocker_agent: BlockerAgent | None = None,
        db_path=None,
    ) -> None:
        self.rag = rag_service or RAGService(db_path=db_path)
        self.db_path = db_path or getattr(self.rag, "db_path", None)
        self.scope_agent = scope_agent or ScopeAgent(db_path=self.db_path)
        self.risk_agent = risk_agent or RiskAgent(db_path=self.db_path)
        self.blocker_agent = blocker_agent or BlockerAgent(db_path=self.db_path)
        self.ingestion = self.rag.ingestion

    def _record_execution(
        self,
        project_id: str,
        agent_name: str,
        status: str,
        started_at: str,
        completed_at: str,
        summary: str,
        error_msg: str | None = None,
        raw_output: str = "{}",
    ) -> None:
        with get_connection(self.rag.db_path) as conn:
            conn.execute(
                """
                INSERT INTO agent_executions (
                    id, project_id, agent_name, status, started_at, completed_at,
                    summary, error_message, raw_output_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"exec_{uuid.uuid4().hex[:10]}",
                    project_id,
                    agent_name,
                    status,
                    started_at,
                    completed_at,
                    summary,
                    error_msg,
                    raw_output,
                ),
            )

    def run_scope_agent(self, project_id: str) -> ScopeAgentOutput:
        """Retrieve scope-focused chunks and invoke ScopeAgent."""
        self.ingestion.ensure_project_exists(project_id)
        start = utc_now_iso()
        chunks = self.rag.retrieve_context(
            project_id=project_id,
            query="project objectives scope deliverables milestones deadlines responsibilities charter requirements",
            top_k=10,
        )
        try:
            output = self.scope_agent.run(project_id, chunks)
            end = utc_now_iso()
            self._record_execution(
                project_id,
                "Scope & Deliverables Agent",
                "success",
                start,
                end,
                summary=f"Extracted {len(output.objectives)} objectives, {len(output.milestones)} milestones, and {len(output.deliverables)} deliverables.",
                raw_output=output.model_dump_json(),
            )
            return output
        except Exception as exc:
            end = utc_now_iso()
            logger.exception("ScopeAgent failed for project %s", project_id)
            self._record_execution(
                project_id,
                "Scope & Deliverables Agent",
                "failed",
                start,
                end,
                summary="Execution failed.",
                error_msg=str(exc),
            )
            raise

    def run_risk_agent(self, project_id: str) -> RiskAgentOutput:
        """Retrieve risk-focused chunks and invoke RiskAgent."""
        self.ingestion.ensure_project_exists(project_id)
        start = utc_now_iso()
        chunks = self.rag.retrieve_context(
            project_id=project_id,
            query="schedule risks delays defects technical debt dependency gaps delivery challenges impediments blockers",
            top_k=10,
        )
        try:
            output = self.risk_agent.run(project_id, chunks)
            end = utc_now_iso()
            self._record_execution(
                project_id,
                "Risk Detection & Delivery Forecasting Agent",
                "success",
                start,
                end,
                summary=f"Identified {len(output.risks)} risks with forecast confidence: {output.delivery_forecast.forecast_confidence}.",
                raw_output=output.model_dump_json(),
            )
            return output
        except Exception as exc:
            end = utc_now_iso()
            logger.exception("RiskAgent failed for project %s", project_id)
            self._record_execution(
                project_id,
                "Risk Detection & Delivery Forecasting Agent",
                "failed",
                start,
                end,
                summary="Execution failed.",
                error_msg=str(exc),
            )
            raise

    def run_blocker_agent(self, project_id: str) -> BlockerAgentOutput:
        """Retrieve blocker/action-item chunks and invoke BlockerAgent."""
        self.ingestion.ensure_project_exists(project_id)
        start = utc_now_iso()
        chunks = self.rag.retrieve_context(
            project_id=project_id,
            query="unresolved blockers impediments pending decisions assigned action items tasks deadlines owners",
            top_k=10,
        )
        try:
            output = self.blocker_agent.run(project_id, chunks)
            end = utc_now_iso()
            self._record_execution(
                project_id,
                "Blocker & Action Item Identification Agent",
                "success",
                start,
                end,
                summary=f"Extracted {len(output.blockers)} blockers, {len(output.pending_decisions)} decisions, and {len(output.action_items)} action items.",
                raw_output=output.model_dump_json(),
            )
            return output
        except Exception as exc:
            end = utc_now_iso()
            logger.exception("BlockerAgent failed for project %s", project_id)
            self._record_execution(
                project_id,
                "Blocker & Action Item Identification Agent",
                "failed",
                start,
                end,
                summary="Execution failed.",
                error_msg=str(exc),
            )
            raise

    def run_all(self, project_id: str) -> OrchestratorResponse:
        """
        Execute all three agents independently, validate schemas,
        aggregate intelligence, and return a unified report.
        """
        self.ingestion.ensure_project_exists(project_id)
        executions: list[AgentExecutionSummary] = []
        scope_out = None
        risk_out = None
        blocker_out = None

        # 1. Scope Agent
        try:
            scope_out = self.run_scope_agent(project_id)
            executions.append(
                AgentExecutionSummary(
                    agent_name="Scope & Deliverables Agent",
                    status="success",
                    summary=f"Extracted {len(scope_out.objectives)} objectives, {len(scope_out.milestones)} milestones, and {len(scope_out.deliverables)} deliverables.",
                )
            )
        except Exception as exc:
            executions.append(
                AgentExecutionSummary(
                    agent_name="Scope & Deliverables Agent",
                    status="failed",
                    error_message=str(exc),
                )
            )

        # 2. Risk Agent
        try:
            risk_out = self.run_risk_agent(project_id)
            executions.append(
                AgentExecutionSummary(
                    agent_name="Risk Detection & Delivery Forecasting Agent",
                    status="success",
                    summary=f"Identified {len(risk_out.risks)} risks with forecast confidence: {risk_out.delivery_forecast.forecast_confidence}.",
                )
            )
        except Exception as exc:
            executions.append(
                AgentExecutionSummary(
                    agent_name="Risk Detection & Delivery Forecasting Agent",
                    status="failed",
                    error_message=str(exc),
                )
            )

        # 3. Blocker Agent
        try:
            blocker_out = self.run_blocker_agent(project_id)
            executions.append(
                AgentExecutionSummary(
                    agent_name="Blocker & Action Item Identification Agent",
                    status="success",
                    summary=f"Extracted {len(blocker_out.blockers)} blockers, {len(blocker_out.pending_decisions)} decisions, and {len(blocker_out.action_items)} action items.",
                )
            )
        except Exception as exc:
            executions.append(
                AgentExecutionSummary(
                    agent_name="Blocker & Action Item Identification Agent",
                    status="failed",
                    error_message=str(exc),
                )
            )

        overall_status = "success" if all(e.status == "success" for e in executions) else "partial_failure"

        return OrchestratorResponse(
            project_id=project_id,
            llm_configured=settings.is_gemini_configured(),
            overall_status=overall_status,
            executions=executions,
            scope=scope_out,
            risks=risk_out,
            blockers=blocker_out,
        )
