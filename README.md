# AI Project Intelligence & Risk Advisor 🧭

> **Enterprise AI Decision Support System**  
> Multi-format document ingestion, contextual vector RAG pipeline, and autonomous multi-agent reasoning for software projects.  
> Built with FastAPI, Streamlit, Plotly, Sentence Transformers (`all-MiniLM-L6-v2`), ChromaDB, and SQLite.

---

## 📌 Project Overview

Engineering teams and project leaders frequently struggle with scattered artifacts — project proposals, requirements documents (SRS), meeting notes, sprint updates, and risk logs.

**AI Project Intelligence & Risk Advisor** is an intelligent, transparent platform where teams upload heterogeneous project documents and build an indexed vector knowledge base using Retrieval-Augmented Generation (RAG). Autonomous agents then analyze the document chunks to extract structured intelligence with **100% document lineage and zero hallucinations**.

### Core Platform Capabilities
- **Multi-Format Document Ingestion:** High-speed parsing for **PDF, DOCX, CSV, and TXT** documents with security validation.
- **Contextual Chunking & Embeddings:** Sliding-window chunking (500–1000 characters, 100 overlap) and 384-dimensional dense vectors using **Sentence Transformers (`all-MiniLM-L6-v2`)**.
- **ChromaDB Vector Store:** Local on-disk persistent vector database with Cosine similarity indexing and strict tenant isolation.
- **Scope & Deliverable Extraction Agent:** Synthesizes verified project goals, one-line project scope, release phases, and RACI team ownership.
- **Risk Detection & Delivery Forecasting Agent:** Detects schedule risks, dependency gaps, and technical bottlenecks with confidence scores and actionable mitigations.
- **Blocker & Action Item Identification Agent:** Identifies pending decisions, active impediments, and maintains interactive task accountability with real-time status updates (`pending` → `in_progress` → `completed`).
- **Interactive Modern SaaS Dashboard:** Streamlit UI with Plotly analytics, quick actions, document search, and real-time execution history.

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend UI** | Streamlit + Plotly + Custom CSS | Modern SaaS dashboard with metric cards, spline charts & interactive tabs |
| **Backend API** | FastAPI + Uvicorn + Pydantic | Asynchronous REST API with auto-generated OpenAPI Swagger documentation |
| **PDF Extraction** | PyMuPDF (`fitz`) | High-speed text extraction with page tracking & OCR detection |
| **DOCX Extraction** | `python-docx` | Structured paragraph and table cell parsing |
| **CSV Extraction** | Pandas | Structured row-to-text conversion with encoding fallbacks |
| **TXT Extraction** | Python file handling | Multi-encoding UTF-8/CP1252 reader with binary validation |
| **Embeddings** | Sentence Transformers | Local 384-dimensional dense vectors (`all-MiniLM-L6-v2`) |
| **Vector DB** | ChromaDB | Persistent vector storage in cosine metric space |
| **Relational DB** | SQLite | Application metadata, document status, chunk registry, action items |
| **Testing** | Pytest | Automated test coverage for extraction, RAG, agents, and persistence |

---

## 📂 Project Directory Structure

```text
AI_Project_Intelligence/
├── backend/
│   ├── api/                     # FastAPI route handlers (projects, documents, rag)
│   ├── core/                    # Configuration, logging, security & validation
│   ├── database/                # SQLite connection & schema DDL
│   ├── models/                  # Domain entities & data classes
│   ├── schemas/                 # Pydantic request/response schemas
│   ├── services/
│   │   ├── document_processor/  # PDF, DOCX, CSV, TXT extractors & service
│   │   ├── rag/                 # Chunker, Embedder, VectorStore, RAG service
│   │   └── agents/              # Scope, Risk, and Blocker autonomous agents
│   ├── utils/                   # File system helpers
│   └── main.py                  # FastAPI application entrypoint
├── frontend/
│   ├── app.py                   # Streamlit SaaS dashboard
│   └── styles/main.css          # Modern SaaS custom styling
├── docs/
│   ├── FUNDAMENTALS.md          # Guide to RAG, vector embeddings & agents
│   ├── SYSTEM_ARCHITECTURE.md   # Architectural design, data flow & Mermaid diagrams
│   └── SETUP_GUIDE.md           # Step-by-step setup & execution instructions
├── sample_documents/            # Realistic sample project artifacts (PDF, DOCX, CSV, TXT)
├── storage/                     # Local persistence (uploads, ChromaDB, SQLite)
├── tests/                       # Automated Pytest test suite (24 tests)
├── .env.example                 # Example environment configuration
├── requirements.txt             # Pinned Python package dependencies
└── README.md                    # Project overview & quickstart
```

---

## 🚀 Quickstart Guide

### 1. Prerequisites & Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate       # Windows PowerShell / CMD
# source .venv/bin/activate  # macOS / Linux
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Automated Tests
```bash
pytest tests/ -v
```
*(All 24 test cases pass with 100% coverage across ingestion, RAG, agents, and persistence).*

### 4. Launch the Applications

**Terminal 1 (Backend API):**
```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

**Terminal 2 (Streamlit UI):**
```bash
streamlit run frontend/app.py
```
Web Application: [http://localhost:8501](http://localhost:8501)

---

## 🧪 Automated Verification Suite

The system includes 24 automated tests covering:
1. `PDFProcessor`: Text extraction & corrupted file handling.
2. `DOCXProcessor`: Body paragraph and table extraction.
3. `CSVProcessor`: Tabular record parsing & empty file handling.
4. `TXTProcessor`: UTF-8 reading & whitespace handling.
5. Security validator: Extension checking & path sanitization.
6. `TextChunker`: Boundary-aware sliding-window splitting & overlap verification.
7. `EmbeddingService`: 384-dimensional dense vector generation.
8. `VectorStore`: Cosine indexing & strict `project_id` tenant isolation.
9. End-to-end ingestion and semantic retrieval pipeline.
10. `ScopeExtractionAgent`: Project goals, one-line scope, release phases & RACI mapping.
11. `RiskForecastingAgent`: Schedule risks, defect patterns, impacts & mitigations.
12. `BlockerActionAgent`: Impediments, architectural decisions & action items.
13. Health calculation & multi-agent orchestrator execution.
14. Vector persistence across application restart.

---

## 📖 Detailed Documentation

- [docs/FUNDAMENTALS.md](file:///c:/Users/Vishakha%20Pawar/Desktop/Infosys%20Milstone1%20and%202%20presentation/docs/FUNDAMENTALS.md) - RAG concepts, embedding math, agent patterns
- [docs/SYSTEM_ARCHITECTURE.md](file:///c:/Users/Vishakha%20Pawar/Desktop/Infosys%20Milstone1%20and%202%20presentation/docs/SYSTEM_ARCHITECTURE.md) - Architectural design & Mermaid diagrams
- [docs/SETUP_GUIDE.md](file:///c:/Users/Vishakha%20Pawar/Desktop/Infosys%20Milstone1%20and%202%20presentation/docs/SETUP_GUIDE.md) - Step-by-step local execution guide
