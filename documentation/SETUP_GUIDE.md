# Complete Setup & User Guide
**AI Project Intelligence & Risk Advisor**

This guide provides end-to-end instructions for installing prerequisites, configuring local environments, running the FastAPI backend and Streamlit frontend, and navigating the 8 interactive modules.

---

## 1. System Requirements

- **Operating System:** Windows 10/11, macOS (Intel/Apple Silicon), or Linux (Ubuntu 20.04+)
- **Python Version:** Python 3.11 or Python 3.12 (Recommended)
- **RAM:** Minimum 4 GB, Recommended 8 GB
- **Disk Space:** ~800 MB (covers virtual environment dependencies and cached Sentence Transformers weights)

---

## 2. Quick-Start Installation

### Step 1: Open Workspace Terminal
Navigate into the project root directory:
```bash
cd "AI_Project_Intelligence"
```

### Step 2: Initialize Virtual Environment
Create and activate an isolated Python virtual environment:
```bash
# Windows PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Required Dependencies
Install the required packages using pip:
```bash
pip install -r requirements.txt
```
*(Dependencies include: `fastapi`, `uvicorn`, `streamlit`, `plotly`, `pymupdf`, `python-docx`, `pandas`, `sentence-transformers`, `chromadb`, `pydantic`, `pytest`, `python-dotenv`)*

### Step 4: Configure Environment Settings
Create a local `.env` configuration file from the template:
```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux / macOS
cp .env.example .env
```

**Environment Parameters Explained:**
| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `DATABASE_PATH` | `storage/project_intelligence.db` | Path to persistent SQLite database |
| `CHROMA_PERSIST_DIRECTORY` | `storage/chroma` | Path to persistent ChromaDB vectors |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Fast 384-dimensional dense sentence embedder |
| `HF_HUB_OFFLINE` | `1` | Forces local offline embedding lookup without network latency |
| `GOOGLE_API_KEY` | *(Optional)* | Gemini API key for cloud LLM reasoning (extractive fallback active if omitted) |

---

## 3. Running Automated Tests

Run the complete test suite to verify all ingestion pipelines, RAG semantic search, multi-agent modules, and API routes:

```bash
# Run entire test suite (24 tests)
.venv\Scripts\pytest -v

# Run individual milestone test suites
.venv\Scripts\pytest tests/test_milestone1_ingestion_and_rag.py -v
.venv\Scripts\pytest tests/test_milestone2_agents.py -v
.venv\Scripts\pytest tests/test_api_endpoints.py -v
.venv\Scripts\pytest tests/test_phase11_intelligence_and_health.py -v
```

**Expected Result:**
```
============================= 24 passed in 45.85s ==============================
```

---

## 4. Running the Application

The system architecture consists of two concurrent processes:
1. **Backend Service:** FastAPI REST API running on port `8000`.
2. **Frontend Service:** Streamlit Web Application running on port `8501`.

### Terminal 1: Launch Backend API
```bash
.venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Service URL:** `http://127.0.0.1:8000`
- **Interactive Swagger Documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc API Documentation:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### Terminal 2: Launch Streamlit Dashboard
```bash
.venv\Scripts\streamlit.exe run frontend/app.py --server.port 8501
```
- **Application URL:** [http://localhost:8501](http://localhost:8501)

---

## 5. Walkthrough of the 8 Interactive Dashboard Pages

Once `http://localhost:8501` is open in your browser:

### 1. 📊 Executive Dashboard
- **Overview:** Displays high-level health score, active document count, risk severity gauges, and critical alerts.
- **Action:** Select an active workspace in the sidebar, or review real-time KPI metric cards.

### 2. 📁 Document Ingestion
- **Overview:** Drag-and-drop document upload center supporting `.pdf`, `.docx`, `.csv`, and `.txt`.
- **One-Click Preload:** Click the **"📥 Load All 5 Sample Files"** button to immediately ingest realistic sample project documents:
  - `Project_Charter_and_SRS.pdf` (Project scope, requirements, milestone targets)
  - `Sprint_Meeting_Notes.docx` (Discussion points, impediments, decisions)
  - `Sprint_Tasks_Backlog.csv` (Task statuses, story points, assignees)
  - `Defect_Log.csv` (Logged bugs, severity levels, root causes)
  - `Project_Status_and_Impediments.txt` (Schedule slips, vendor dependencies)

### 3. 🔍 Semantic RAG Explorer
- **Overview:** Test semantic vector similarity queries directly against indexed chunks.
- **Action:** Enter a question (e.g., *"What third-party integrations are required?"*), adjust the Top-K slider, and observe cosine similarity rankings, chunk IDs, and source document citations.

### 4. 🎯 Scope & Deliverables
- **Overview:** Run the **Scope & Deliverable Extraction Agent**.
- **Results:** Displays project objectives, verified in-scope/out-of-scope boundaries, deliverables, key milestones, and missing requirements grounded in uploaded documents.

### 5. ⚠️ Risk Radar & Forecasts
- **Overview:** Run the **Risk Detection & Delivery Forecasting Agent**.
- **Results:** Interactive Plotly risk matrix (Likelihood vs. Impact), categorized risk breakdown (Technical, Schedule, Resource, Quality, Operational, Security), and schedule slippage forecasts with cited document evidence.

### 6. 🚧 Blockers & Action Items
- **Overview:** Run the **Blocker & Action Item Agent**.
- **Results:** Actionable tabular tracking of critical project blockers, unmade decisions, and assigned action items without fabricated deadlines or hallucinated assignees.

### 7. 🩺 Project Health Scoring
- **Overview:** Transparent, mathematically explainable health evaluation.
- **Scoring Breakdown:**
  - Schedule Health (25%)
  - Task Execution Rate (25%)
  - Risk Severity Profile (25%)
  - Blocker Impairment (15%)
  - Dependency Stability (10%)
- **Data Sufficiency Guard:** Explains why scores are adjusted and flags missing document types.

### 8. 💬 Conversational AI Assistant & Documentation Generator
- **Conversational Q&A:** Chat with project documents. Every response includes exact source citations and page numbers.
- **Documentation Generator:** 1-click generation of professional Markdown artifacts:
  - Agile User Stories
  - Comprehensive Risk Register
  - Action Items Action Plan
  - Executive Meeting Summary
  - Project Charter
