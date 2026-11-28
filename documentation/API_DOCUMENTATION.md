# FastAPI REST API Specification
**AI Project Intelligence & Risk Advisor**

The backend is built with FastAPI, providing asynchronous, typed, OpenAPI-compliant endpoints for project lifecycle management, document ingestion, RAG semantic search, multi-agent analysis, project health scoring, and grounded conversational intelligence.

- **Base URL:** `http://127.0.0.1:8000`
- **Interactive Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc UI:** `http://127.0.0.1:8000/redoc`

---

## 1. System & Health Endpoints

### `GET /`
Returns system status, service version, and verification of healthy backend operational status.

**Response (200 OK):**
```json
{
  "name": "AI Project Intelligence & Risk Advisor API",
  "version": "1.0.0",
  "status": "operational",
  "docs_url": "/docs"
}
```

### `GET /health`
Liveness and readiness probe for containerized and automated health checks.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "database": "connected",
  "chroma": "available"
}
```

---

## 2. Project Management (`/api/v1/projects`)

### `POST /api/v1/projects`
Creates a new project workspace.

**Request Body:**
```json
{
  "name": "Fintech Mobile Banking App",
  "description": "Next-generation mobile banking solution."
}
```
**Response (201 Created):**
```json
{
  "id": "proj_1a2b3c4d",
  "name": "Fintech Mobile Banking App",
  "description": "Next-generation mobile banking solution.",
  "created_at": "2026-11-26T10:00:00Z"
}
```

### `GET /api/v1/projects`
Lists all registered projects with summary counts.

**Response (200 OK):**
```json
[
  {
    "id": "proj_1a2b3c4d",
    "name": "Fintech Mobile Banking App",
    "description": "Next-generation mobile banking solution.",
    "document_count": 5,
    "created_at": "2026-11-26T10:00:00Z"
  }
]
```

### `GET /api/v1/projects/{project_id}`
Retrieves metadata and full statistics for a specific project.

### `DELETE /api/v1/projects/{project_id}`
Deletes a project, including relational records, document files, and ChromaDB vector embeddings.

---

## 3. Document Ingestion (`/api/v1/documents`)

### `POST /api/v1/documents/upload`
Uploads a project document (PDF, DOCX, CSV, TXT) with SHA-256 deduplication and auto-chunking.

**Form Data:**
- `file`: Binary file upload (`multipart/form-data`)
- `project_id`: Target project ID (`string`)

**Response (201 Created):**
```json
{
  "document_id": "doc_9z8y7x6w",
  "filename": "Project_Charter_and_SRS.pdf",
  "file_type": "pdf",
  "file_size": 24810,
  "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "page_count": 3,
  "chunk_count": 8,
  "status": "indexed",
  "message": "File processed and indexed successfully."
}
```

### `GET /api/v1/documents/project/{project_id}`
Returns all uploaded documents associated with a project.

### `GET /api/v1/documents/{document_id}`
Retrieves metadata and extracted text preview for a document.

### `POST /api/v1/documents/{document_id}/reprocess`
Re-extracts, re-chunks, and re-embeds an existing document.

### `DELETE /api/v1/documents/{document_id}`
Removes the document from SQLite and purges its vectors from ChromaDB.

---

## 4. Semantic RAG Search (`/api/v1/rag`)

### `POST /api/v1/rag/query`
Executes semantic vector search against indexed document chunks with project isolation.

**Request Body:**
```json
{
  "project_id": "proj_1a2b3c4d",
  "query": "What are the core security and biometric authentication requirements?",
  "top_k": 4,
  "min_similarity": 0.35
}
```

**Response (200 OK):**
```json
{
  "query": "What are the core security and biometric authentication requirements?",
  "results": [
    {
      "chunk_id": "chunk_abc123",
      "document_id": "doc_9z8y7x6w",
      "document_name": "Project_Charter_and_SRS.pdf",
      "page_number": 2,
      "text": "All customer logins must require biometric verification (Face ID or Fingerprint) combined with AES-256 encrypted payload storage.",
      "similarity_score": 0.8842
    }
  ],
  "total_chunks_searched": 32
}
```

### `GET /api/v1/rag/chunks/{project_id}`
Lists indexed chunks, token counts, and chunk boundaries for audit and debugging.

---

## 5. Multi-Agent Pipeline (`/api/v1/agents`)

### `POST /api/v1/agents/scope`
Executes the Scope & Deliverable Extraction Agent.

**Request Body:**
```json
{
  "project_id": "proj_1a2b3c4d"
}
```

**Response (200 OK):**
```json
{
  "project_name": "Fintech Mobile Banking App",
  "overall_objective": "Deliver a secure, compliant mobile banking application for retail clients.",
  "scope_in": ["Biometric authentication", "Real-time account transfer", "Transaction statement exports"],
  "scope_out": ["Cryptocurrency trading", "Commercial loans"],
  "milestones": [
    {
      "title": "Milestone 1: Ingestion & Core Security",
      "due_date": "2026-12-15",
      "status": "In Progress"
    }
  ],
  "responsibilities": [
    {"role": "Lead Architect", "assignee": "Alex Chen", "responsibilities": ["System design", "Security compliance"]}
  ],
  "deliverables": ["Mobile App iOS/Android", "Audit logging backend", "PCI-DSS documentation"],
  "missing_information": ["Disaster recovery RTO/RPO requirements unspecified in charter."]
}
```

### `POST /api/v1/agents/risks`
Executes the Risk Detection & Delivery Forecasting Agent. Returns categorized risks (Technical, Schedule, Resource, Quality, Operational, Security), severity ratings, grounded evidence citations, mitigations, and schedule forecasts.

### `POST /api/v1/agents/blockers`
Executes the Blocker & Action Item Agent. Identifies hard impediments, unmade decisions, and pending action items with strict grounding.

### `POST /api/v1/agents/orchestrate`
Triggers the full multi-agent orchestration pipeline sequentially with audit trail logging.

**Response (200 OK):**
```json
{
  "project_id": "proj_1a2b3c4d",
  "execution_id": "exec_55aa66bb",
  "status": "completed",
  "agents_executed": ["ScopeAgent", "RiskAgent", "BlockerAgent"],
  "summary": {
    "scope_extracted": true,
    "risks_identified": 6,
    "blockers_identified": 3,
    "action_items_recorded": 5
  }
}
```

### `GET /api/v1/agents/history/{project_id}`
Returns execution audit logs including input tokens, output tokens, durations, and agent statuses.

---

## 6. Project Health & Insights (`/api/v1/insights`)

### `GET /api/v1/insights/health/{project_id}`
Computes the deterministic, explainable 5-dimension project health score.

**Response (200 OK):**
```json
{
  "overall_score": 78.5,
  "health_tier": "Fair",
  "breakdown": {
    "schedule": {"score": 75.0, "weight": 0.25, "reasoning": "Milestone 2 shows mild 3-day critical path slippage."},
    "tasks": {"score": 85.0, "weight": 0.25, "reasoning": "82% sprint task completion rate."},
    "risks": {"score": 68.0, "weight": 0.25, "reasoning": "1 critical security vulnerability recorded in defect log."},
    "blockers": {"score": 80.0, "weight": 0.15, "reasoning": "1 active blocking item under review."},
    "dependencies": {"score": 90.0, "weight": 0.10, "reasoning": "Third-party payment gateway API sandbox validated."}
  },
  "critical_risks_count": 1,
  "open_blockers_count": 1,
  "top_recommendations": [
    "Resolve DEF-002 authentication bypass patch before Sprint 2 closes.",
    "Finalize SMS OTP provider pricing decision to unlock 2FA integration."
  ]
}
```

### `POST /api/v1/insights/chat`
Conversational project intelligence assistant. Queries indexed project documents and returns answers strictly grounded in document evidence with citations.

**Request Body:**
```json
{
  "project_id": "proj_1a2b3c4d",
  "message": "What is the blocker related to payment processing?"
}
```

**Response (200 OK):**
```json
{
  "reply": "According to the Sprint 1 Meeting Notes (Page 2), payment gateway integration is currently blocked awaiting production sandbox credentials and mutual TLS certificate signing from FinTech Partner Bank.",
  "citations": [
    {
      "document_name": "Sprint_Meeting_Notes.docx",
      "page_number": 2,
      "snippet": "Gateway integration blocked on bank signing MTLS cert."
    }
  ],
  "session_id": "sess_8899aabb"
}
```

### `POST /api/v1/insights/generate-doc`
Generates structured project artifacts (User Stories, Risk Register, Action Items, Meeting Summary, Project Summary).

**Request Body:**
```json
{
  "project_id": "proj_1a2b3c4d",
  "doc_type": "risk_register"
}
```

---

## 7. Error Handling & Status Codes

All endpoints adhere to standard HTTP status codes:
- `200 OK`: Request succeeded.
- `201 Created`: Resource successfully created.
- `400 Bad Request`: Validation failure, corrupt file, or unsupported MIME type.
- `404 Not Found`: Project, document, or chunk does not exist.
- `422 Unprocessable Entity`: Request body failed Pydantic schema validation.
- `500 Internal Server Error`: Unhandled server exception with redacted stack trace.
