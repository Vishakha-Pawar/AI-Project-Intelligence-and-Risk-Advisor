"""File storage helpers for safely persisting and deleting uploaded project artifacts."""

import uuid
from pathlib import Path
from backend.core.config import settings
from backend.core.security import sanitize_filename


def get_project_upload_dir(project_id: str) -> Path:
    """Return and ensure the isolated upload directory for a specific project."""
    safe_project_id = sanitize_filename(project_id)
    project_dir = settings.upload_dir / safe_project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    return project_dir


def save_uploaded_bytes(project_id: str, original_filename: str, content: bytes) -> tuple[str, Path]:
    """
    Save uploaded bytes under a unique safe filename inside the project's directory.
    Returns (stored_filename, full_path).
    """
    safe_name = sanitize_filename(original_filename)
    unique_prefix = uuid.uuid4().hex[:8]
    stored_filename = f"{unique_prefix}_{safe_name}"
    target_dir = get_project_upload_dir(project_id)
    target_path = target_dir / stored_filename
    target_path.write_bytes(content)
    return stored_filename, target_path


def delete_stored_file(storage_path: str) -> None:
    """Safely remove an uploaded file from disk if it exists."""
    path = Path(storage_path)
    if path.exists() and path.is_file():
        path.unlink()
