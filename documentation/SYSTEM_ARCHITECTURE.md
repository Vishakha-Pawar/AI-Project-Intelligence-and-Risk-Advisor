# System Architecture: AI Project Intelligence & Risk Advisor

## 1. Executive Summary

Software engineering teams and academic project groups accumulate numerous uncoordinated project artifacts across planning, requirements, meeting transcripts, and sprint task lists. **AI Project Intelligence & Risk Advisor** is an end-to-end intelligent platform that ingests these heterogeneous artifacts (PDF, DOCX, CSV, TXT), constructs a unified vector knowledge base with local embeddings, and applies a multi-agent pipeline to extract scope, detect grounded schedule and dependency risks, track blockers, forecast delivery challenges, calculate a deterministic project health score, and support conversational queries.

---

## 2. End-to-End System Architecture Diagram

```mermaid
flowchart TD
    subgraph UI ["User Interface Layer (Streamlit)"]
        U1["Dashboard & Analytics (Plotly)"]
        U2["Document Management (Upload & Status)"]
        U3["Scope & Milestones Explorer"]
        U4["Risk & Delivery Forecast"]
        U5["Blockers & Action Items (Interactive)"]
        U6["Conversational AI Assistant"]
        U7["Documentation Generator"]
        U8["Project Health Monitor"]
    end

    subgraph API ["REST API Layer (FastAPI & Uvicorn)"]
        E1["/projects API"]
        E2["/documents API"]
        E3["/rag/query API"]
        E4["/agents (Scope, Risk, Blocker, Run-All)"]
        E5["/health & /documentation APIs"]
        E6["/chat Assistant API"]
    end

    subgraph INGEST ["Document Ingestion & Processing"]
        P1["PDFProcessor (PyMuPDF)"]
        P2["DOCXProcessor (python-docx)"]
        P3["CSVProcessor (Pandas)"]
        P4["TXTProcessor (UTF-8)"]
        VAL["Security Validator (Size, Signature, Path)"]
    end

    subgraph STORAGE ["Storage & Persistence Layer"]
        DB[("SQLite Metadata & Entities")]
        VDB[("ChromaDB Vector Store (Cosine Space)")]
        FS[("Storage Disk: storage/uploads/{project_id}")]
    end

    subgraph RAG_LAYER ["RAG & Retrieval Engine"]
        CHK["Text Chunker (Overlap & Boundary Aware)"]
        EMB["Sentence Transformers (all-MiniLM-L6-v2)"]
        RET["Project-Scoped Semantic Search"]
    end

    subgraph AGENTS ["Multi-Agent Intelligence System"]
        ORCH["Central Orchestrator"]
        A1["Scope & Deliverables Agent"]
        A2["Risk Detection & Delivery Forecasting Agent"]
        A3["Blocker & Action Item Agent"]
        A4["Documentation Generation Agent"]
        HS["Deterministic Health Scoring Engine"]
    end

    subgraph LLM ["Inference Provider"]
        GEM["Google Gemini API (Official google-genai SDK)"]
        FALLBACK["Extractive Grounded Fallback (when API key absent)"]
    end

    UI --> API
    API --> INGEST
    INGEST --> VAL
    VAL --> FS
    INGEST --> STORAGE
    INGEST --> CHK
    CHK --> EMB
    EMB --> VDB
    API --> RAG_LAYER
    RAG_LAYER --> RET
    RET --> VDB
    API --> ORCH
    ORCH --> RET
    ORCH --> A1 & A2 & A3 & A4
    A1 & A2 & A3 --> LLM
    ORCH --> HS
    HS --> DB
    ORCH --> DB
```

---

## 3. Module Responsibilities

| Module | Location | Primary Responsibilities |
| :--- | :--- | :--- |
| **Streamlit UI** | `frontend/` | Multi-page SaaS interface, responsive metric cards, Plotly charts, interactive forms. |
| **FastAPI Backend** | `backend/api/` | RESTful endpoints with OpenAPI/Swagger docs, Pydantic validation, CORS, error handling. |
| **Security & Guardrails** | `backend/core/` | Extension whitelist, magic header check, path sanitization, prompt injection delimiters. |
| **Document Processors** | `backend/services/document_processor/` | Modular extractors for PDF, DOCX, CSV, TXT preserving page and row lineage. |
| **RAG Engine** | `backend/services/rag/` | Boundary-aware chunking, dense vector embeddings, ChromaDB cosine similarity search. |
| **Multi-Agent Pipeline** | `backend/services/agents/` | Grounded extraction of scope, risks, blockers, documentation, and health scoring. |
| **Persistence** | `backend/database/` | SQLite for metadata, relational entities, agent execution history, and audit trails. |

---

## 4. Key Design Decisions

1. **Strict Project Isolation**: Every document, chunk, vector query, risk, and action item is strictly indexed and retrieved with an explicit `project_id` filter.
2. **Local Embeddings**: `all-MiniLM-L6-v2` runs locally via Sentence Transformers without external latency or cost, ensuring reliable similarity search even offline.
3. **No Fake Responses**: If an API key is not configured, the platform explicitly switches to an informative, extractive grounded mode with verbatim source citations rather than fabricating answers.
4. **Untrusted Document Delimiters**: Uploaded project content is wrapped in `<document_evidence source="...">` XML blocks to prevent prompt injection from affecting system prompts.
