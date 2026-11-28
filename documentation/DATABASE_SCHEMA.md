# Database Schema: AI Project Intelligence & Risk Advisor

The system employs a dual-storage pattern:
1. **SQLite (`storage/project_intelligence.db`)**: High-performance relational metadata, project definitions, entity records, action-item states, audit logs, and generated documentation.
2. **ChromaDB (`storage/chroma`)**: Vector database storing dense text-chunk embeddings and document metadata for semantic retrieval.

---

## 1. Relational Entity Relationship Diagram

```mermaid
erDiagram
    PROJECTS ||--o{ DOCUMENTS : "owns"
    PROJECTS ||--o{ DOCUMENT_CHUNKS : "contains"
    PROJECTS ||--o{ PROJECT_SCOPE : "defines"
    PROJECTS ||--o{ PROJECT_MILESTONES : "schedules"
    PROJECTS ||--o{ RISKS : "exposes"
    PROJECTS ||--o{ BLOCKERS : "tracks"
    PROJECTS ||--o{ ACTION_ITEMS : "assigns"
    PROJECTS ||--o{ AGENT_EXECUTIONS : "records"
    PROJECTS ||--o{ GENERATED_DOCUMENTATION : "generates"
    PROJECTS ||--o{ CHAT_HISTORY : "logs"
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : "chunks into"

    PROJECTS {
        string id PK
        string name
        string description
        string created_at
        string updated_at
    }

    DOCUMENTS {
        string id PK
        string project_id FK
        string filename
        string original_filename
        string file_type
        int file_size
        string file_hash
        string storage_path
        string upload_timestamp
        string extracted_content
        int page_count
        int chunk_count
        string processing_status
        string error_message
        string metadata_json
    }

    DOCUMENT_CHUNKS {
        string id PK
        string document_id FK
        string project_id FK
        int chunk_index
        int page_number
        int char_count
        int token_estimate
        string preview_text
        string metadata_json
        string created_at
    }

    PROJECT_SCOPE {
        string id PK
        string project_id FK
        string extracted_project_name
        string objectives_json
        string scope_json
        string responsibilities_json
        string deliverables_json
        string missing_information_json
        string raw_output_json
        string updated_at
    }

    PROJECT_MILESTONES {
        string id PK
        string project_id FK
        string name
        string deadline
        string status
        string source
        string created_at
    }

    RISKS {
        string id PK
        string project_id FK
        string risk_code
        string title
        string category
        string severity
        string description
        string evidence_json
        string potential_impact
        string affected_milestones_json
        string recommendation
        string confidence
        string delivery_forecast_json
        string created_at
    }

    BLOCKERS {
        string id PK
        string project_id FK
        string blocker_code
        string item_type
        string description
        string status
        string impact
        string evidence_json
        string responsible_person
        string created_at
    }

    ACTION_ITEMS {
        string id PK
        string project_id FK
        string task_code
        string description
        string assigned_to
        string deadline
        string status
        string source
        string updated_at
    }

    AGENT_EXECUTIONS {
        string id PK
        string project_id FK
        string agent_name
        string status
        string started_at
        string completed_at
        string summary
        string error_message
        string raw_output_json
    }

    GENERATED_DOCUMENTATION {
        string id PK
        string project_id FK
        string doc_type
        string title
        string content_markdown
        string source_summary
        string created_at
    }

    CHAT_HISTORY {
        string id PK
        string project_id FK
        string role
        string message
        string sources_json
        string created_at
    }
```

---

## 2. Table Specifications

### `projects`
Stores high-level workspace project entities.
- `id` (TEXT, PK): Unique project identifier (e.g., `proj_alpha`).
- `name` (TEXT, NOT NULL): Human-readable name.
- `description` (TEXT): High-level description.
- `created_at` / `updated_at` (TEXT): ISO-8601 UTC timestamps.

### `documents`
Tracks all uploaded project artifacts and extraction outcomes.
- `file_hash` (TEXT, NOT NULL): SHA-256 digest preventing duplicate ingestion within the same project.
- `processing_status` (TEXT): Lifecycle states: `pending` -> `extracted` -> `indexed` (or `ocr_required` / `failed`).
- `page_count` / `chunk_count` (INTEGER): Metrics for user visibility.

### `document_chunks`
Stores relational metadata and text previews for every chunk embedded in ChromaDB.
- `page_number` (INTEGER): Preserves document-page lineage for citations.
- `char_count` / `token_estimate` (INTEGER): For chunk inspection.

### `risks`
Normalized grounded risk registry extracted by Agent 2.
- `category` (TEXT): `Schedule Risk`, `Dependency Risk`, `Resource Risk`, `Technical Risk`, `Delivery Risk`, `Documentation Risk`.
- `severity` (TEXT): `Critical`, `High`, `Medium`, `Low`.
- `evidence_json` (TEXT): Array of verbatim citations extracted from documents.

### `blockers` & `action_items`
Tracks operational impediments, decisions pending signoff, and assigned actions.
- Allows user status toggles (`open`, `in_progress`, `resolved`, `completed`).

### Indexes
Explicit secondary indexes are applied on `project_id` and compound `(project_id, file_hash)` for all tables to ensure sub-millisecond query isolation.
