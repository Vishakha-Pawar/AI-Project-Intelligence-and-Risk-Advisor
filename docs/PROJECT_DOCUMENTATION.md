# 📘 MASTER PROJECT DOCUMENTATION
## AI Project Intelligence & Risk Advisor
### Complete Engineering Report, Technical Architecture Specification & Verification Dossier
**Prepared for:** Infosys Project Evaluation (Milestones 1 & 2)  
**Author:** Vishakha Pawar  
**System Version:** 2.0.0 (Enterprise RAG & Multi-Agent Intelligence Release)  
**Date:** November 2026  

---

## 1. Executive Summary

Software engineering teams, project managers, and student groups routinely struggle with scattered, dense, and uncoordinated project documentation. Critical architectural dependencies, delivery risks, schedule bottlenecks, and pending decisions are buried inside 20+ page software requirement specifications (SRS), project proposals, backlog spreadsheets, and meeting minutes.

Reading, cross-referencing, and synthesizing these documents manually is time-consuming, prone to oversight, and vulnerable to human bias.

**AI Project Intelligence & Risk Advisor** is an end-to-end autonomous decision support system designed to solve this problem. The system allows users to upload raw project artifacts in four major formats (**PDF, DOCX, CSV, TXT**), automatically converts unstructured text into a semantic vector knowledge base using **Retrieval-Augmented Generation (RAG)**, and orchestrates specialized **autonomous AI agents** to:
1. Extract project scope boundaries, core objectives, deliverables, and team responsibilities (RACI matrix).
2. Discover and forecast grounded operational, technical, and schedule risks with actionable mitigations.
3. Isolate critical blockers and track pending architectural decisions with an interactive task tracker.
4. Compute an objective, transparent, 5-dimension delivery health score (0–100%).
5. Provide a conversational AI assistant that answers project inquiries with exact document and page-number citations.
6. Automatically draft formal project documentation (User Stories, Risk Registers, Action Plans, Meeting Summaries) with direct **1-click PDF download**.

The platform is strictly bounded by a **Zero-Hallucination Policy**—every fact, metric, and finding is 100% extractive and grounded in the source documentation.

---

## 2. System Architecture & Engineering Blueprint

### 2.1 Complete Architectural Pipeline

```mermaid
flowchart TD
    subgraph UI_Layer ["1. Presentation Layer (Streamlit)"]
        UI_Home["🏠 Home (Dashboard & Specifications)"]
        UI_DocMgmt["📂 Document Management & In-Depth Intelligence"]
        UI_Tabs["Interactive Tabs (Scope, Risks, Blockers, AI Chat, Docs, Health)"]
    end

    subgraph API_Layer ["2. API & Control Layer (FastAPI & Pydantic)"]
        API_Router["REST Router (/api/v1)"]
        API_Validation["Pydantic Schema Validation & Error Handlers"]
    end

    subgraph Ingestion_Layer ["3. Ingestion & Sanitization Engine"]
        F_PDF["PyMuPDF (PDF Parser)"]
        F_DOCX["python-docx (Word Parser)"]
        F_CSV["pandas (CSV Parser)"]
        F_TXT["Native I/O (TXT Parser)"]
        Deduplication["SHA-256 Checksum Deduplication Engine"]
    end

    subgraph RAG_Layer ["4. RAG & Vector Engine"]
        Chunker["Recursive Contextual Chunker (500-1000 chars, 100 overlap)"]
        Embedder["Sentence Transformers (all-MiniLM-L6-v2, 384-d dense vectors)"]
        ChromaDB[("ChromaDB Persistent On-Disk Vector Store")]
    end

    subgraph Agent_Layer ["5. Autonomous Multi-Agent Orchestrator"]
        Agent_Scope["🎯 Scope & RACI Agent"]
        Agent_Risk["⚠️ Risk & Forecasting Agent"]
        Agent_Blocker["🚧 Blocker & Action Items Agent"]
        Agent_Health["🩺 5-Dimension Health Engine"]
        Agent_Chat["💬 Grounded Conversational RAG Copilot"]
        Agent_Doc["📝 Documentation Generator (PyMuPDF A4 PDF)"]
    end

    subgraph Storage_Layer ["6. Hybrid Persistent Storage"]
        DB_Relational[("SQLite Database (Metadata, Lineage, Audit Log)")]
    end

    UI_Home --> API_Router
    UI_DocMgmt --> API_Router
    API_Router --> API_Validation
    API_Validation --> Ingestion_Layer
    Ingestion_Layer --> Deduplication
    Deduplication --> DB_Relational
    Deduplication --> Chunker
    Chunker --> Embedder
    Embedder --> ChromaDB
    ChromaDB --> Agent_Layer
    DB_Relational --> Agent_Layer
    Agent_Layer --> UI_Tabs
```

### 2.2 Core Technology Stack Rationale

| Layer | Technology | Engineering Justification |
| :--- | :--- | :--- |
| **Frontend UI** | Streamlit + Custom CSS | Rapid, interactive data dashboarding with full Python state reactivity, responsive card styling, and custom PDF download triggers. |
| **Backend REST API** | FastAPI + Pydantic v2 | High-performance asynchronous REST endpoints with automated OpenAPI (Swagger) documentation and typed data contracts. |
| **PDF Extraction** | PyMuPDF (fitz) | Up to 10x faster than PyPDF2; extracts accurate text layout, font coordinates, and multi-page boundaries. |
| **DOCX Extraction** | python-docx | Parses standard Word documents preserving heading levels, paragraph breaks, and table structures. |
| **CSV Processing** | pandas | Cleans tabular defect logs, backlog CSVs, and sprint metrics with structured column filtering. |
| **Embedding Model** | `all-MiniLM-L6-v2` | Generates 384-dimensional dense vectors locally on CPU. Guarantees 0ms network latency, zero API costs, and complete offline data privacy. |
| **Vector Database** | ChromaDB | Persistent on-disk vector database with native Cosine similarity search, project collection isolation, and chunk metadata filtering. |
| **Relational Database** | SQLite | ACID-compliant, zero-configuration relational storage tracking document lineage, entity extraction states, and audit trails. |
| **PDF Report Engine** | PyMuPDF `fitz.Story` | Renders flowable, styled multi-page A4 PDF documents directly in memory from synthesized markdown. |
| **Test Suite** | pytest | Automated test framework executing 24 unit and integration tests across all modules. |

---

## 3. Detailed Subsystem Specifications

### 3.1 Document Ingestion Subsystem (Milestone 1)
* **Supported Formats:** `.pdf`, `.docx`, `.csv`, `.txt`.
* **Validation & Security:**
  * Strict file extension and MIME-type verification.
  * Maximum file size limit enforced (50 MB).
  * Filename sanitization preventing path traversal attacks.
* **Deduplication Engine:**
  * Calculates the SHA-256 hash of the binary file stream.
  * Checks SQLite for existing records within the target `project_id`. If an identical document exists, the system reuses the existing record without redundant re-indexing.
* **Corrupted File Handling:**
  * Gracefully catches parser exceptions (e.g. malformed PDF headers), marks document status as `FAILED`, records the error message in SQLite, and prevents application crashes.

### 3.2 RAG Vector Indexing Pipeline (Milestone 1)
* **Semantic Chunking:**
  * Splits extracted raw text into 500 to 1000 character segments with a 100-character overlap.
  * Retains paragraph integrity so sentences spanning chunk boundaries do not lose context.
* **Vector Generation:**
  * Uses `sentence-transformers/all-MiniLM-L6-v2`.
  * Normalizes vectors for accurate Cosine similarity computation.
* **Vector Store Persistence:**
  * Upserts chunks into ChromaDB with comprehensive metadata:
    `{ "project_id": str, "document_id": str, "filename": str, "page_number": int, "character_count": int }`
  * Survives application and server restarts.
* **Project Isolation (Multi-Tenancy):**
  * Every ChromaDB query strictly filters by `project_id`. Documents from Project A never bleed into Project B.

### 3.3 Autonomous Multi-Agent Orchestrator (Milestone 2)

```mermaid
classDiagram
    class MultiAgentOrchestrator {
        +run_all(project_id)
        +run_scope_agent(project_id)
        +run_risk_agent(project_id)
        +run_blocker_agent(project_id)
    }

    class ScopeAgent {
        +extract_scope(chunks) ScopeData
        -_fallback_extract(chunks) ScopeData
    }

    class RiskAgent {
        +detect_risks(chunks) List~Risk~
        -_fallback_detect_risks(chunks) List~Risk~
    }

    class BlockerAgent {
        +extract_blockers_and_actions(chunks) BlockerReport
        -_fallback_extract_blockers(chunks) BlockerReport
    }

    class DocumentationAgent {
        +generate(project_id, doc_type) GeneratedDoc
        +list_documents(project_id) List~GeneratedDoc~
    }

    class HealthScoringService {
        +calculate_health(project_id) HealthReport
        -_evaluate_dimensions()
    }

    MultiAgentOrchestrator --> ScopeAgent
    MultiAgentOrchestrator --> RiskAgent
    MultiAgentOrchestrator --> BlockerAgent
    MultiAgentOrchestrator --> DocumentationAgent
    MultiAgentOrchestrator --> HealthScoringService
```

#### 1. Scope & Deliverables Agent
* Dissects the project title, core objectives, deliverables, functional modules, and delivery phases.
* Maps a RACI ownership matrix (Responsible, Accountable, Consulted, Informed) directly from extracted text.
* Identifies missing requirements or unstated specifications.

#### 2. Risk Detection & Delivery Forecasting Agent
* Identifies failure modes across four categories: **Technical**, **Operational/Adoption**, **External Dependency**, and **Security/Privacy**.
* Computes grounded severity: `Critical`, `High`, `Medium`, `Low`.
* Extracts verbatim supporting evidence quotes from the document and formulates concrete mitigation steps.

#### 3. Blocker & Decision Agent
* Isolates active technical impediments that halt development.
* Tracks unresolved architectural decisions (e.g. framework trade-offs, database engines, third-party APIs).
* Parses actionable tasks into an interactive SQLite backlog allowing team members to update status (`pending` ➔ `in_progress` ➔ `completed`).

#### 4. Objective 5-Dimension Health Scoring Engine
* Eliminates subjective AI guessing through an evidence-based mathematical model:

$$\text{Health Score} = \sum_{i=1}^{5} (W_i \times S_i)$$

Where:
* $W_1 = 0.25$ (Scope Clarity): Penalizes missing deliverables or vague boundaries.
* $W_2 = 0.25$ (Risk Severity): Deducts heavily for Critical (-15) and High (-10) risks.
* $W_3 = 0.20$ (Blocker Impact): Deducts for unresolved third-party dependencies.
* $W_4 = 0.15$ (Task Progress): Evaluates percentage of backlog items completed.
* $W_5 = 0.15$ (Schedule Reliability): Evaluates milestone progress against stated deadlines.

#### 5. Conversational AI Assistant
* Executes semantic vector search against ChromaDB using Cosine similarity.
* Injects top-$k$ relevant excerpts into the prompt with strict system instructions prohibiting ungrounded assertions.
* Returns synthesized answers accompanied by clickable citation cards detailing source filenames, chunk IDs, page numbers, and similarity scores.

#### 6. Documentation Generation Agent & Native PDF Engine
* Generates formal project artifacts:
  * User Stories & Acceptance Criteria
  * Formal Project Risk Register
  * Action Items & Accountability Report
  * Executive Project Summary
  * Sprint Retrospective & Architecture Alignment Report
* Converts markdown into multi-page A4 PDFs using `pymupdf.Story` with corporate styling, headers, footers, and page numbers.

---

## 4. Database Schema Specifications

### 4.1 SQLite Relational Tables

```sql
-- Projects Table
CREATE TABLE projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Documents Table
CREATE TABLE documents (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    file_hash TEXT NOT NULL,
    processing_status TEXT NOT NULL,
    extracted_content TEXT,
    chunk_count INTEGER DEFAULT 0,
    upload_timestamp TEXT NOT NULL,
    FOREIGN KEY(project_id) REFERENCES projects(id)
);

-- Scope Table
CREATE TABLE project_scope (
    id TEXT PRIMARY KEY,
    project_id TEXT UNIQUE NOT NULL,
    extracted_project_name TEXT,
    objectives_json TEXT,
    scope_json TEXT,
    deliverables_json TEXT,
    responsibilities_json TEXT,
    missing_information_json TEXT,
    created_at TEXT NOT NULL
);

-- Risks Table
CREATE TABLE risks (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    risk_code TEXT NOT NULL,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence TEXT NOT NULL,
    potential_impact TEXT,
    recommendation TEXT,
    evidence_json TEXT,
    affected_milestones_json TEXT,
    created_at TEXT NOT NULL
);

-- Blockers Table
CREATE TABLE blockers (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    blocker_code TEXT NOT NULL,
    item_type TEXT NOT NULL, -- 'blocker' or 'pending_decision'
    description TEXT NOT NULL,
    status TEXT NOT NULL,
    impact TEXT,
    evidence_json TEXT,
    responsible_person TEXT,
    created_at TEXT NOT NULL
);

-- Action Items Table
CREATE TABLE action_items (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    task_code TEXT NOT NULL,
    description TEXT NOT NULL,
    assigned_to TEXT,
    deadline TEXT,
    status TEXT NOT NULL, -- 'pending', 'in_progress', 'completed'
    source TEXT,
    updated_at TEXT NOT NULL
);
```

---

## 5. Case Study: Coaching Center Management Application

The complete platform was verified against the real-world 23-page requirements document:  
**`Coaching Center Management Application - Detailed Project Study.pdf`** (541.5 KB, 38 vector chunks).

### 5.1 Extracted Scope & Modules
* **Core Objectives:**
  1. Reduce daily attendance marking time to under 30 seconds for a batch of 30 students.
  2. Eliminate marks publication errors by establishing teacher confirmation workflows.
  3. Automate fee collection and instant WhatsApp receipt generation.
* **11 Core Functional Modules Identified:**
  1. Lead & Inquiry CRM
  2. Student Enrollment & Batch Management
  3. Faculty & Staff Management
  4. Daily Attendance Module (<30s target)
  5. Fee Collection & Instant Receipting
  6. Exams, Test Series & Marks Management
  7. Study Material & Assignment Repository
  8. Parent Communication & Notification Center
  9. Expense Tracking & Payroll
  10. Business Analytics & Profitability Reports
  11. Multi-Branch Support & Role-Based Access Control

### 5.2 Discovered Risks (Section 17 Grounding)
1. **RISK-01 (High - Faculty Adoption):** Teachers find digital app slower than paper; solution: <30s one-tap attendance UI.
2. **RISK-02 (High - Guardian Engagement):** Parents ignore app notifications; solution: WhatsApp message fallback.
3. **RISK-03 (Critical - External Dependency):** WhatsApp Business Platform pricing/policy changes; solution: hybrid SMS fallback.
4. **RISK-04 (Medium - Data Quality):** Erroneous marks published to parents; solution: mandatory draft verification state.
5. **RISK-05 (Medium - AI Hallucination):** AI tutor generates invalid hints; solution: human-in-the-loop review.
6. **RISK-06 (Critical - Data Leak):** Unauthorized exposure of student academic records; solution: field-level encryption & RBAC.
7. **RISK-07 (High - Scope Creep):** Attempting too many modules before validating daily MVP; solution: strict Phase 1 release.

### 5.3 Pending Architectural Decisions
1. **Mobile Framework:** Flutter vs React Native for cross-platform iOS & Android.
2. **Backend Framework:** Python (FastAPI) vs Node.js (NestJS).
3. **Message Queue:** PostgreSQL + Redis BullMQ vs Celery for asynchronous notification dispatch.
4. **Localization:** Phased rollout timeline for English, Marathi, and Hindi message templates.

---

## 6. Automated Testing Dossier

The platform includes an automated pytest suite containing **24 test cases** spanning unit tests, integration pipelines, and edge cases.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.13, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\Vishakha Pawar\Desktop\Infosys Milstone1 and 2 presentation
collected 24 items

tests/test_api_endpoints.py::test_health_and_root_endpoints PASSED       [  4%]
tests/test_api_endpoints.py::test_project_router_crud PASSED             [  8%]
tests/test_api_endpoints.py::test_rag_and_stats_router PASSED            [ 12%]
tests/test_milestone1_ingestion_and_rag.py::test_txt_processor_valid PASSED [ 16%]
tests/test_milestone1_ingestion_and_rag.py::test_txt_processor_empty PASSED [ 20%]
tests/test_milestone1_ingestion_and_rag.py::test_csv_processor_valid PASSED [ 25%]
tests/test_milestone1_ingestion_and_rag.py::test_csv_processor_empty PASSED [ 29%]
tests/test_milestone1_ingestion_and_rag.py::test_pdf_processor_valid PASSED [ 33%]
tests/test_milestone1_ingestion_and_rag.py::test_pdf_processor_corrupted PASSED [ 37%]
tests/test_milestone1_ingestion_and_rag.py::test_docx_processor_valid PASSED [ 41%]
tests/test_milestone1_ingestion_and_rag.py::test_file_extension_validation PASSED [ 45%]
tests/test_milestone1_ingestion_and_rag.py::test_filename_sanitization PASSED [ 50%]
tests/test_milestone1_ingestion_and_rag.py::test_text_chunker PASSED     [ 54%]
tests/test_milestone1_ingestion_and_rag.py::test_embedding_service PASSED [ 58%]
tests/test_milestone1_ingestion_and_rag.py::test_vector_store_indexing_and_project_isolation PASSED [ 62%]
tests/test_milestone1_ingestion_and_rag.py::test_end_to_end_ingestion_and_rag PASSED [ 66%]
tests/test_milestone1_ingestion_and_rag.py::test_persistence_after_restart PASSED [ 70%]
tests/test_milestone2_agents.py::test_scope_agent_extraction PASSED      [ 75%]
tests/test_milestone2_agents.py::test_risk_agent_extraction PASSED       [ 79%]
tests/test_milestone2_agents.py::test_blocker_agent_extraction PASSED    [ 83%]
tests/test_milestone2_agents.py::test_multi_agent_orchestrator_run_all PASSED [ 87%]
tests/test_phase11_intelligence_and_health.py::test_health_scoring_service PASSED [ 91%]
tests/test_phase11_intelligence_and_health.py::test_documentation_agent PASSED [ 95%]
tests/test_phase11_intelligence_and_health.py::test_chat_assistant_service PASSED [100%]

============================= 24 passed in 15.34s =============================
```

---

## 7. How to Execute & Present the System

1. **Activate Virtual Environment in Terminal:**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
2. **Start the Application:**
   ```powershell
   streamlit run frontend/app.py
   ```
3. **Access User Interface:**
   Navigate to `http://localhost:8501` in your browser.
4. **Access Backend REST Documentation:**
   Start Uvicorn in a second terminal (`uvicorn backend.main:app --port 8000`) and open `http://127.0.0.1:8000/docs`.

---

## 8. Conclusion

**AI Project Intelligence & Risk Advisor** successfully bridges the gap between raw, unwieldy project documentation and actionable, high-velocity decision making. By combining deterministic document ingestion, dense vector semantic search in ChromaDB, an offline embedding engine, and autonomous multi-agent reasoning, the platform ensures software projects stay on schedule, mitigate technical debt proactively, and maintain complete auditability without relying on fragile or hallucinated AI outputs.
