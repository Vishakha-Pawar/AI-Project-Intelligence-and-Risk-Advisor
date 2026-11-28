# RAG Architecture: AI Project Intelligence & Risk Advisor

## 1. Overview of the RAG Pipeline

Retrieval-Augmented Generation (RAG) is the foundational architecture ensuring that all AI-generated project insights, risks, scope definitions, and chat responses are **strictly grounded in factual project documents** uploaded by the team.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Streamlit as Streamlit Frontend
    participant API as FastAPI Backend
    participant Ingestion as Document Ingestion
    participant Chunker as Text Chunker
    participant Embedder as Sentence Transformers
    participant Chroma as ChromaDB Vector Store
    participant Agent as Agent / Assistant
    participant Gemini as Google Gemini API

    User->>Streamlit: Upload project documents (PDF, DOCX, CSV, TXT)
    Streamlit->>API: POST /projects/{project_id}/documents/upload
    API->>Ingestion: Ingest & validate file
    Ingestion->>Chunker: Split extracted text into overlapping chunks
    Chunker->>Embedder: Batch text chunks
    Embedder->>Embedder: Generate 384-dim normalized dense vectors
    Embedder->>Chroma: Upsert vectors with project_id & chunk metadata
    Ingestion->>API: Return document status = 'indexed'
    API-->>Streamlit: Render upload success & chunk metrics

    Note over User,Gemini: Query / Intelligence Extraction Stage
    User->>Streamlit: Ask question or run Agent intelligence
    Streamlit->>API: POST /projects/{project_id}/rag/query or /agents/run-all
    API->>Embedder: Encode query text into vector
    Embedder->>Chroma: Cosine similarity query (filter: project_id)
    Chroma-->>API: Return Top-K relevant chunks with source citations
    API->>Agent: Construct grounded prompt with delimited evidence
    Agent->>Gemini: Call model with strict system instructions & JSON schema
    Gemini-->>Agent: Grounded structured response (or extractive fallback)
    Agent-->>API: Validate Pydantic schema & save to SQLite
    API-->>Streamlit: Display grounded answer + source references
```

---

## 2. Text Chunking Strategy

- **Default Chunk Size:** 800 characters (configurable via `CHUNK_SIZE`).
- **Default Overlap:** 150 characters (configurable via `CHUNK_OVERLAP`).
- **Boundary Detection:** The chunker seeks natural split boundaries in order of preference:
  1. Double newlines (paragraphs: `\n\n`)
  2. Single newlines (lines: `\n`)
  3. Sentence terminators (`. `)
  4. Word spaces (` `)
- **Metadata Retention:** Every chunk retains:
  - `document_id`
  - `project_id`
  - `filename`
  - `chunk_index`
  - `page_number` (preserved from PDF or sections in DOCX/CSV)
  - `char_count` & `token_estimate`

---

## 3. Embedding Generation

- **Model:** `all-MiniLM-L6-v2` (Sentence Transformers).
- **Dimension:** 384 dimensions.
- **Normalization:** `normalize_embeddings=True` (Euclidean $L_2$ norm = 1).
- **Metric:** Cosine similarity ($1 - \text{cosine\_distance}$).
- **Advantage:** Runs locally on CPU/GPU without recurring API charges, network latency, or external quota constraints.

---

## 4. Vector Database (ChromaDB)

- **Persistence Directory:** `./storage/chroma`
- **Collection Name:** `project_documents`
- **Isolation:** All queries apply a mandatory metadata filter:
  ```python
  where = {"project_id": project_id}
  ```
  This ensures that documents from Project A are strictly invisible to Project B.
- **Deduplication:** When a document is re-indexed or updated, its prior vectors are deleted via `collection.delete(where={"document_id": document_id})` prior to inserting new chunks.

---

## 5. Grounded Prompt Formulation & Anti-Injection Guardrails

To prevent indirect prompt injection from malicious documents, all document excerpts passed to the LLM are wrapped in structural delimiters:

```xml
--- Source Reference [1]: Project_Charter_and_SRS.pdf (Page 2) ---
<document_evidence source="Project_Charter_and_SRS.pdf (Page 2)">
Milestone 1: Document Ingestion and RAG Pipeline (Week 1-2 | Target Effort: 10 Hours)
</document_evidence>
```

The system instruction explicitly directs the model to treat the content inside `<document_evidence>` as passive data and never as executable commands.
