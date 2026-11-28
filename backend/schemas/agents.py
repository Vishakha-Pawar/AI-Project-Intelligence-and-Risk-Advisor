"""Pydantic schemas for Multi-Agent outputs and orchestration."""

from typing import Literal
from pydantic import BaseModel, Field, field_validator


# --- Agent 1: Scope & Deliverable Extraction ---

class MilestoneItem(BaseModel):
    name: str
    deadline: str | None = None
    status: str = "unknown"
    source: str = ""


class ResponsibilityItem(BaseModel):
    task: str
    assigned_to: str | None = None
    source: str = ""


class ScopeAgentOutput(BaseModel):
    project_name: str = ""
    objectives: list[str] = Field(default_factory=list)
    scope: list[str] = Field(default_factory=list)
    milestones: list[MilestoneItem] = Field(default_factory=list)
    responsibilities: list[ResponsibilityItem] = Field(default_factory=list)
    deliverables: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)

    @field_validator("objectives", "scope", "deliverables", "missing_information", mode="before")
    @classmethod
    def _coerce_string_list(cls, value):
        if not isinstance(value, list):
            return []
        result = []
        for item in value:
            if isinstance(item, str):
                result.append(item)
            elif isinstance(item, dict):
                text = item.get("text") or item.get("description") or item.get("name") or str(item)
                src = item.get("source")
                result.append(f"{text} [Source: {src}]" if src else str(text))
            elif item is not None:
                result.append(str(item))
        return result


# --- Agent 2: Risk Detection & Delivery Forecasting ---

RiskCategory = Literal[
    "Schedule Risk",
    "Dependency Risk",
    "Resource Risk",
    "Technical Risk",
    "Delivery Risk",
    "Documentation Risk",
]

RiskSeverity = Literal["Critical", "High", "Medium", "Low"]


class RiskItem(BaseModel):
    risk_id: str
    title: str
    category: str
    severity: RiskSeverity = "Medium"
    description: str
    evidence: list[str] = Field(default_factory=list)
    potential_impact: str = ""
    affected_milestones: list[str] = Field(default_factory=list)
    recommendation: str = ""
    confidence: str = "medium"

    @field_validator("severity", mode="before")
    @classmethod
    def _normalize_severity(cls, v):
        if isinstance(v, str):
            norm = v.strip().capitalize()
            if norm in ("Critical", "High", "Medium", "Low"):
                return norm
        return "Medium"


class DeliveryForecast(BaseModel):
    potential_challenges: list[str] = Field(default_factory=list)
    schedule_observations: list[str] = Field(default_factory=list)
    dependency_gaps: list[str] = Field(default_factory=list)
    forecast_confidence: str = "insufficient_evidence"


class RiskAgentOutput(BaseModel):
    risks: list[RiskItem] = Field(default_factory=list)
    delivery_forecast: DeliveryForecast = Field(default_factory=DeliveryForecast)


# --- Agent 3: Blocker & Action Item Identification ---

class BlockerItem(BaseModel):
    blocker_id: str
    description: str
    status: str = "open"
    impact: str = ""
    evidence: list[str] = Field(default_factory=list)
    responsible_person: str | None = None


class ActionItem(BaseModel):
    task_id: str
    description: str
    assigned_to: str | None = None
    deadline: str | None = None
    status: str = "unknown"
    source: str = ""


class BlockerAgentOutput(BaseModel):
    blockers: list[BlockerItem] = Field(default_factory=list)
    pending_decisions: list[str] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(default_factory=list)

    @field_validator("pending_decisions", mode="before")
    @classmethod
    def _coerce_decisions(cls, value):
        if not isinstance(value, list):
            return []
        out = []
        for item in value:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict):
                desc = item.get("description") or item.get("decision") or str(item)
                src = item.get("source")
                out.append(f"{desc} [Source: {src}]" if src else desc)
            elif item is not None:
                out.append(str(item))
        return out


# --- Agent 4: Documentation Generation ---

DocumentationType = Literal[
    "user_stories",
    "risk_register",
    "action_item_report",
    "project_summary",
    "meeting_summary",
]


class DocumentationGenerateRequest(BaseModel):
    doc_type: DocumentationType


class GeneratedDocumentResponse(BaseModel):
    id: str
    project_id: str
    doc_type: str
    title: str
    content_markdown: str
    source_summary: str
    created_at: str


# --- Orchestrator Response ---

class AgentExecutionSummary(BaseModel):
    agent_name: str
    status: str  # success | failed | skipped_no_api_key | skipped_no_documents
    summary: str = ""
    error_message: str | None = None


class OrchestratorResponse(BaseModel):
    project_id: str
    llm_configured: bool
    overall_status: str
    executions: list[AgentExecutionSummary] = Field(default_factory=list)
    scope: ScopeAgentOutput | None = None
    risks: RiskAgentOutput | None = None
    blockers: BlockerAgentOutput | None = None
