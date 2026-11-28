"""SQLite database initialization and connection helpers."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from backend.core.config import settings
from backend.core.logging_config import get_logger

logger = get_logger(__name__)

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

-- 1. Projects
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 2. Documents
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    file_hash TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    upload_timestamp TEXT NOT NULL,
    extracted_content TEXT DEFAULT '',
    page_count INTEGER DEFAULT 0,
    chunk_count INTEGER DEFAULT 0,
    processing_status TEXT NOT NULL DEFAULT 'pending',
    error_message TEXT DEFAULT NULL,
    metadata_json TEXT DEFAULT '{}',
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 3. Extracted chunks metadata
CREATE TABLE IF NOT EXISTS document_chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    project_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    page_number INTEGER DEFAULT NULL,
    char_count INTEGER NOT NULL,
    token_estimate INTEGER NOT NULL,
    preview_text TEXT NOT NULL,
    metadata_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 4. Project scope
CREATE TABLE IF NOT EXISTS project_scope (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL UNIQUE,
    extracted_project_name TEXT DEFAULT '',
    objectives_json TEXT DEFAULT '[]',
    scope_json TEXT DEFAULT '[]',
    responsibilities_json TEXT DEFAULT '[]',
    deliverables_json TEXT DEFAULT '[]',
    missing_information_json TEXT DEFAULT '[]',
    raw_output_json TEXT DEFAULT '{}',
    updated_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 5. Project milestones
CREATE TABLE IF NOT EXISTS project_milestones (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    name TEXT NOT NULL,
    deadline TEXT DEFAULT NULL,
    status TEXT NOT NULL DEFAULT 'unknown',
    source TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 6. Risks
CREATE TABLE IF NOT EXISTS risks (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    risk_code TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    evidence_json TEXT DEFAULT '[]',
    potential_impact TEXT DEFAULT '',
    affected_milestones_json TEXT DEFAULT '[]',
    recommendation TEXT DEFAULT '',
    confidence TEXT DEFAULT 'medium',
    delivery_forecast_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 7. Blockers (and pending decisions)
CREATE TABLE IF NOT EXISTS blockers (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    blocker_code TEXT NOT NULL,
    item_type TEXT NOT NULL DEFAULT 'blocker',
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    impact TEXT DEFAULT '',
    evidence_json TEXT DEFAULT '[]',
    responsible_person TEXT DEFAULT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 8. Action items
CREATE TABLE IF NOT EXISTS action_items (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    task_code TEXT NOT NULL,
    description TEXT NOT NULL,
    assigned_to TEXT DEFAULT NULL,
    deadline TEXT DEFAULT NULL,
    status TEXT NOT NULL DEFAULT 'unknown',
    source TEXT DEFAULT '',
    updated_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 9. Agent execution history
CREATE TABLE IF NOT EXISTS agent_executions (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    summary TEXT DEFAULT '',
    error_message TEXT DEFAULT NULL,
    raw_output_json TEXT DEFAULT '{}',
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 10. Generated documentation
CREATE TABLE IF NOT EXISTS generated_documentation (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    title TEXT NOT NULL,
    content_markdown TEXT NOT NULL,
    source_summary TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 11. Conversational assistant history
CREATE TABLE IF NOT EXISTS chat_history (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    role TEXT NOT NULL,
    message TEXT NOT NULL,
    sources_json TEXT DEFAULT '[]',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- Indexes for fast project-scoped lookups
CREATE INDEX IF NOT EXISTS idx_documents_project ON documents(project_id);
CREATE INDEX IF NOT EXISTS idx_documents_hash ON documents(project_id, file_hash);
CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_chunks_project ON document_chunks(project_id);
CREATE INDEX IF NOT EXISTS idx_milestones_project ON project_milestones(project_id);
CREATE INDEX IF NOT EXISTS idx_risks_project ON risks(project_id);
CREATE INDEX IF NOT EXISTS idx_blockers_project ON blockers(project_id);
CREATE INDEX IF NOT EXISTS idx_action_items_project ON action_items(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_exec_project ON agent_executions(project_id);
CREATE INDEX IF NOT EXISTS idx_gen_docs_project ON generated_documentation(project_id);
CREATE INDEX IF NOT EXISTS idx_chat_project ON chat_history(project_id);
"""


def init_db(db_path: Path | None = None) -> None:
    """Create all SQLite tables and indexes if they do not already exist."""
    target_path = db_path or settings.database_path
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path), check_same_thread=False)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        logger.debug("SQLite database initialized at %s", target_path)
    finally:
        conn.close()


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row_factory=sqlite3.Row and foreign keys enabled."""
    target_path = db_path or settings.database_path
    conn = sqlite3.connect(str(target_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
