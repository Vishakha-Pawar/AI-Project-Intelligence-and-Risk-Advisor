# System Architecture & Design: AI Project Intelligence & Risk Advisor

**Milestone 1 Core Design Document**

---

## 1. Overall System Architecture

The **AI Project Intelligence & Risk Advisor** is structured as a decoupled client-server architecture consisting of a modern **Streamlit frontend**, a high-performance **FastAPI backend**, a modular **Document Ingestion Engine**, and a persistent **ChromaDB + SQLite dual-persistence store**.

```mermaid
flowchart TD
    subgraph CLIENT ["Frontend Presentation Layer (Streamlit)"]
        UI_DASH["1. Dashboard & Project Overview"]
        UI_UPL["2. Document Upload Interface"]
        UI_DOCS["3. Document List & Status Management"]
        UI_KB["4. RAG Knowledge Base Inspector"]
        UI_RET["5. Semantic Retrieval Testing Console"]
    end

    subgraph API ["Backend REST API Layer (FastAPI & Uvicorn)"]
        ROUT_P["/api/projects Router"]
        ROUT_D["/api/documents Router"]
        ROUT_R["/api/rag Router"]
    end

    subgraph INGESTION ["Document Ingestion Module"]
        SEC["Security & File Validator\n(Extensions, Signatures, Paths)"]
        PDF_P["PDF Processor (PyMuPDF / fitz)"]
        DOCX_P["DOCX Processor (python-docx)"]
        CSV_P["CSV Processor (Pandas)"]
        TXT_P["TXT Processor (UTF-8 / Encoding Fallback)"]
    end

    subgraph RAG_CORE ["RAG Core Pipeline"]
        CHUNKER["Text Chunker (Overlap & Boundary Aware)"]
        EMBED["Sentence Transformers (all-MiniLM-L6-v2)"]
        RETRIEVER["Similarity Search Engine (Cosine Space)"]
    end

    subgraph PERSISTENCE ["Persistent Storage Layer"]
        SQLITE[("SQLite Database\n(project_intelligence.db)")]
        CHROMA[("ChromaDB Vector Store\n(./storage/chroma)")]
        DISK[("Disk Storage\n(./storage/uploads/{project_id})")]
    end

    subgraph FUTURE_AGENTS ["Future Milestone 2 Multi-Agent Layer (Planned Architecture)"]
        ORCH["Central Multi-Agent Orchestrator"]
        A_SCOPE["Scope & Deliverables Agent"]
        A_RISK["Risk Detection & Forecasting Agent"]
        A_BLOCK["Blocker & Action Item Agent"]
    end

    CLIENT -->|HTTP REST Requests (JSON / multipart)| API
    API --> ROUT_P & ROUT_D & ROUT_R

    ROUT_D --> SEC
    SEC --> DISK
    SEC --> PDF_P & DOCX_P & CSV_P & TXT_P
    PDF_P & DOCX_P & CSV_P & TXT_P --> SQLITE

    ROUT_D --> CHUNKER
    CHUNKER --> EMBED
    EMBED --> CHROMA
    CHUNKER --> SQLITE

    ROUT_R --> RETRIEVER
    RETRIEVER --> EMBED
    RETRIEVER --> CHROMA

    ROUT_R -.->|Future M2 Hook| ORCH
    ORCH -.-> A_SCOPE & A_RISK & A_BLOCK
```

---

## 2. Document Ingestion Workflow

The ingestion module accepts varied document formats, performs integrity checks, extracts text while preserving source metadata, and indexes chunks into ChromaDB.

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Student Team
    participant UI as Streamlit UI
    participant API as FastAPI Backend
    participant Ingestion as Ingestion Service
    participant Processor as Format Extractors
    participant DB as SQLite DB
    participant Chunker as Text Chunker
    participant Embedder as Sentence Transformers
    participant Chroma as ChromaDB Store

    User->>UI: Select Project & Upload Files (PDF, DOCX, CSV, TXT)
    UI->>API: POST /api/projects/{id}/documents/upload
    API->>Ingestion: Validate file extension, size, and magic bytes
    alt Invalid format or empty file
        Ingestion-->>API: Raise FileValidationError (400 Bad Request)
        API-->>UI: Display clear error badge to user
    else Valid file
        Ingestion->>Ingestion: Compute SHA-256 hash (Check duplicate)
        Ingestion->>Ingestion: Store sanitized file to disk: storage/uploads/{project_id}/
        Ingestion->>Processor: Route to PDF / DOCX / CSV / TXT processor
        Processor-->>Ingestion: Return extracted text + page/row metadata
        Ingestion->>DB: Save document metadata (status='extracted')
        Ingestion->>Chunker: Split text into overlapping chunks
        Chunker-->>Ingestion: Return list of TextChunks with lineage
        Ingestion->>Embedder: Compute 384-dimensional dense vectors
        Embedder-->>Ingestion: Return vector embeddings
        Ingestion->>Chroma: Upsert vectors (where project_id = current)
        Ingestion->>DB: Persist chunk records & update status='indexed'
        Ingestion-->>API: DocumentModel response
        API-->>UI: 200 OK + Updated Document & Chunk counts
    end
```

---

## 3. RAG Pipeline Workflow

When a query is entered on the **Retrieval Testing** console:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Retrieval Testing Console
    participant API as FastAPI /api/projects/{id}/rag/query
    participant Embedder as Sentence Transformers (all-MiniLM-L6-v2)
    participant Chroma as ChromaDB Collection (Cosine Distance)

    User->>UI: Enter query: "What are the project deliverables and milestones?"
    UI->>API: POST query payload + top_k=5
    API->>Embedder: embed_query(query_text)
    Embedder-->>API: 384-dim normalized query vector
    API->>Chroma: collection.query(where={"project_id": id}, n_results=5)
    Chroma-->>API: Top matching chunks, distances, and metadata
    API->>API: Compute similarity score: 1.0 - cosine_distance
    API-->>UI: Return ranked chunks with filename, page numbers, and similarity
    UI-->>User: Render ranked cards with similarity badges and exact quotes
```

---

## 4. Document Data Models

### A. Document Entity (`DocumentModel`)
```python
class DocumentModel:
    id: str                    # Unique document ID (e.g. doc_a1b2c3d4)
    project_id: str            # Scoped project ID (e.g. proj_alpha)
    filename: str              # Unique stored filename on disk
    original_filename: str     # Original display name uploaded by user
    file_type: str             # PDF | DOCX | CSV | TXT
    file_size: int             # File size in bytes
    file_hash: str             # SHA-256 digest for duplicate detection
    storage_path: str          # Absolute/relative disk path
    upload_timestamp: str      # UTC ISO-8601 timestamp
    extracted_content: str     # Cleaned full extracted text
    processing_status: str     # pending | extracted | indexed | ocr_required | failed
    page_count: int            # Number of pages or sections
    chunk_count: int           # Number of indexed vector chunks
    error_message: str | None  # Explanatory failure reason if applicable
    metadata: dict             # Additional format-specific metadata
```

### B. Text Chunk Entity (`TextChunk`)
```python
class TextChunk:
    chunk_id: str              # e.g. doc_a1b2_chunk_0
    document_id: str           # Lineage link to source document
    project_id: str            # Mandatory isolation key
    filename: str              # Source filename for human citation
    chunk_index: int           # Sequential chunk index
    text: str                  # Chunk string content
    page_number: int | None    # Source page number (from PDF/sections)
    char_count: int            # Length in characters
    token_estimate: int        # Estimated word/token count
    metadata: dict             # ChromaDB queryable metadata
```

---

## 5. Future Multi-Agent Architecture (Milestone 2 Road Map)

In accordance with Milestone 1 boundaries, the multi-agent system is designed here architecturally, ready for activation in Milestone 2:

1. **Central Multi-Agent Orchestrator (`orchestrator.py`)**:
   - Accepts requests for project intelligence.
   - Dispatches targeted semantic queries to ChromaDB.
   - Sequentially or concurrently invokes specialized agents.
   - Validates agent structured outputs against strict Pydantic schemas.
   - Logs execution timing, token counts, and statuses in SQLite.

2. **Scope & Deliverable Extraction Agent (`scope_agent.py`)**:
   - *Goal*: Extract project name, high-level objectives, scope boundaries, deliverables, and milestones.
   - *Evidence Source*: Project charters, SRS documents, proposals.

3. **Risk Detection & Delivery Forecasting Agent (`risk_agent.py`)**:
   - *Goal*: Detect schedule risks, incomplete technical dependencies, and defect patterns.
   - *Evidence Source*: Defect logs, meeting notes, sprint updates.

4. **Blocker & Action Item Identification Agent (`blocker_agent.py`)**:
   - *Goal*: Identify unresolved impediments, pending architectural decisions, and assigned action items.
   - *Evidence Source*: Standup notes, retrospectives, sprint task sheets.

---

## 6. Component Communication Protocol

- **Frontend to Backend**: Clean JSON and `multipart/form-data` HTTP requests to FastAPI endpoints.
- **Backend to Local File System**: Atomic writes to `./storage/uploads/{project_id}/`.
- **Backend to SQLite**: Thread-safe connection context manager with foreign keys enabled (`PRAGMA foreign_keys = ON;`).
- **Backend to ChromaDB**: Persistent client interfacing local directory `./storage/chroma` using cosine distance space.
- **Backend to Embeddings**: In-process PyTorch model (`all-MiniLM-L6-v2`) cached locally to eliminate network overhead.
