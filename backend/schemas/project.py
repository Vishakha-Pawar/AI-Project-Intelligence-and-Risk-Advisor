"""Pydantic schemas for Project endpoints."""

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, description="Project display name")
    description: str = Field(default="", max_length=2000, description="Optional project description")


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    created_at: str
    updated_at: str
    document_count: int = 0


class ProjectListResponse(BaseModel):
    projects: list[ProjectResponse]
