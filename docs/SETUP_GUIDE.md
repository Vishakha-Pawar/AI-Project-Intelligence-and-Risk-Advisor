# Setup & User Guide: AI Project Intelligence & Risk Advisor (Milestone 1)

Welcome to the **AI Project Intelligence & Risk Advisor** setup guide. This document provides step-by-step instructions for installing dependencies, launching the backend and frontend services, and running automated tests.

---

## 1. System Requirements & Prerequisites

- **Operating System:** Windows 10/11, macOS, or Linux.
- **Python Version:** Python 3.11 or 3.12 (Recommended).
- **Disk Space:** ~500 MB for Python packages and local Sentence Transformers model weights.

---

## 2. Installation & Environment Setup

### Step A: Clone / Open Repository
Open your terminal inside the project directory:
```bash
cd "AI_Project_Intelligence"
```

### Step B: Create & Activate Virtual Environment
Using Python's standard `venv`:
```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

*(Alternatively, if using `uv`: `uv venv .venv --python 3.12` then `.venv\Scripts\activate`)*

### Step C: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step D: Configure Environment Variables
Copy the example configuration file:
```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# Linux / macOS
cp .env.example .env
```
*(Note: For Milestone 1, no external LLM API key is required. The local Sentence Transformers model `all-MiniLM-L6-v2` runs locally.)*

---

## 3. Running Automated Tests

To run the complete test suite verifying text extraction, chunking, embedding generation, ChromaDB vector indexing, semantic search, and restart persistence:

```bash
pytest tests/test_milestone1_ingestion_and_rag.py -v
```

All 14 tests will execute and pass:
- `test_txt_processor_valid`
- `test_txt_processor_empty`
- `test_csv_processor_valid`
- `test_csv_processor_empty`
- `test_pdf_processor_valid`
- `test_pdf_processor_corrupted`
- `test_docx_processor_valid`
- `test_file_extension_validation`
- `test_filename_sanitization`
- `test_text_chunker`
- `test_embedding_service`
- `test_vector_store_indexing_and_project_isolation`
- `test_end_to_end_ingestion_and_rag`
- `test_persistence_after_restart`

---

## 4. Launching the Application

The application consists of two communicating layers:
1. **FastAPI Backend**: Provides REST API endpoints and OpenAPI documentation.
2. **Streamlit Frontend**: Provides the interactive SaaS user interface.

### Running the FastAPI Backend:
In terminal 1:
```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive API Swagger Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Running the Streamlit Frontend:
In terminal 2:
```bash
streamlit run frontend/app.py
```
Frontend Web Dashboard: [http://localhost:8501](http://localhost:8501)

---

## 5. How to Test Milestone 1 in the UI

1. Open [http://localhost:8501](http://localhost:8501) in your browser.
2. In the sidebar, view the active workspace or create a new project.
3. Navigate to **Document Upload**:
   - Upload any `.pdf`, `.docx`, `.csv`, or `.txt` document, or
   - Click **📥 Load All 5 Sample Files** to preload realistic project documents in 1-click.
4. Navigate to **Uploaded Documents**:
   - Expand any document to preview extracted text and page counts.
   - Test "Re-process & Index" or "Delete Document".
5. Navigate to **RAG Knowledge Base**:
   - Inspect vector chunks, token counts, and cosine collection metrics.
6. Navigate to **Retrieval Testing**:
   - Type a natural language query such as *"What are the key deliverables in Milestone 1?"* or *"What defects were reported in Sprint 1?"*.
   - Adjust the Top-K slider.
   - Click **Run Semantic Retrieval** to view mathematically ranked excerpts with exact cosine similarity scores and page numbers.
