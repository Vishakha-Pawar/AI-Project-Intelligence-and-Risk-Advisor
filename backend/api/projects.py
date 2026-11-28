"""FastAPI endpoints for Project management."""

import uuid
from fastapi import APIRouter, HTTPException
from backend.database.db import get_connection
from backend.models.entities import utc_now_iso
from backend.schemas.project import ProjectCreate, ProjectListResponse, ProjectResponse

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(payload: ProjectCreate) -> ProjectResponse:
    """Create a new workspace project."""
    project_id = f"proj_{uuid.uuid4().hex[:8]}"
    now = utc_now_iso()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO projects (id, name, description, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (project_id, payload.name.strip(), payload.description.strip(), now, now),
        )
    return ProjectResponse(
        id=project_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        created_at=now,
        updated_at=now,
        document_count=0,
    )


@router.get("", response_model=ProjectListResponse)
def list_projects() -> ProjectListResponse:
    """List all workspace projects with document count."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT p.*, COUNT(d.id) AS document_count
            FROM projects p
            LEFT JOIN documents d ON p.id = d.project_id
            GROUP BY p.id
            ORDER BY p.created_at DESC
            """
        ).fetchall()
        projects = [
            ProjectResponse(
                id=r["id"],
                name=r["name"],
                description=r["description"] or "",
                created_at=r["created_at"],
                updated_at=r["updated_at"],
                document_count=r["document_count"],
            )
            for r in rows
        ]
    return ProjectListResponse(projects=projects)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str) -> ProjectResponse:
    """Get project metadata by ID."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT p.*, COUNT(d.id) AS document_count
            FROM projects p
            LEFT JOIN documents d ON p.id = d.project_id
            WHERE p.id = ?
            GROUP BY p.id
            """,
            (project_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
        return ProjectResponse(
            id=row["id"],
            name=row["name"],
            description=row["description"] or "",
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            document_count=row["document_count"],
        )
