"""Pydantic schemas for Health Scoring, Action Item updates, Chat, and Dashboard Insights."""

from typing import Any
from pydantic import BaseModel, Field


class ActionItemUpdateRequest(BaseModel):
    status: str = Field(..., min_length=1, max_length=60)


class HealthDimension(BaseModel):
    name: str
    score: float | None = None
    status: str
    weight: float
    explanation: str
    evidence: list[str] = Field(default_factory=list)


class ProjectHealthResponse(BaseModel):
    project_id: str
    overall_score: float | None = None
    status: str  # Healthy | Moderate Attention | At Risk | Critical | Insufficient Data
    sufficient_data: bool
    methodology: str
    dimensions: list[HealthDimension] = Field(default_factory=list)
    data_gaps: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=6, ge=1, le=20)


class ChatSource(BaseModel):
    document_id: str
    filename: str
    page_number: int | None = None
    chunk_index: int
    similarity_score: float
    excerpt: str


class ChatMessageResponse(BaseModel):
    id: str
    project_id: str
    role: str
    message: str
    sources: list[ChatSource] = Field(default_factory=list)
    created_at: str


class ChatReplyResponse(BaseModel):
    reply: str
    grounded: bool
    llm_configured: bool
    sources: list[ChatSource] = Field(default_factory=list)


class DashboardInsightsResponse(BaseModel):
    project_id: str
    project_name: str
    llm_configured: bool
    total_documents: int
    processed_documents: int
    total_chunks: int
    total_risks: int
    high_priority_risks: int
    total_blockers: int
    pending_decisions_count: int
    completed_tasks: int
    pending_tasks: int
    total_milestones: int
    completed_milestones: int
    health: ProjectHealthResponse
    risk_by_severity: dict[str, int] = Field(default_factory=dict)
    risk_by_category: dict[str, int] = Field(default_factory=dict)
    task_status_counts: dict[str, int] = Field(default_factory=dict)
    recent_activities: list[dict[str, Any]] = Field(default_factory=list)
    scope: dict[str, Any] | None = None
    milestones: list[dict[str, Any]] = Field(default_factory=list)
    risks: list[dict[str, Any]] = Field(default_factory=list)
    blockers: list[dict[str, Any]] = Field(default_factory=list)
    pending_decisions: list[str] = Field(default_factory=list)
    action_items: list[dict[str, Any]] = Field(default_factory=list)
    delivery_forecast: dict[str, Any] = Field(default_factory=dict)
