# Project Overview: AI Project Intelligence & Risk Advisor

## 1. Problem Statement

Software engineering teams, agile squads, and student capstone groups generate numerous project artifacts across their project lifecycle:
- High-level proposals and project charters
- Software Requirements Specifications (SRS)
- Meeting minutes and daily standup notes
- Sprint retrospective logs and impediment trackers
- Defect spreadsheets and test matrices
- Task backlogs and effort sizing sheets

Despite generating these artifacts, teams frequently struggle with **reactive problem solving**, **missed milestones**, **undetected technical dependencies**, and **incomplete risk mitigation**. Reading, cross-referencing, and synthesizing scattered documents manually is labor-intensive and frequently overlooked.

---

## 2. Solution: AI Project Intelligence & Risk Advisor

**AI Project Intelligence & Risk Advisor** is an end-to-end intelligent platform that ingests heterogeneous project documents (PDF, DOCX, CSV, TXT), constructs a unified vector knowledge base using Retrieval-Augmented Generation (RAG), and deploys a coordinated Multi-Agent Intelligence System:

1. **Document Ingestion Engine**:
   - Parses PDF, DOCX, CSV, and plain text.
   - Extracts page-indexed text, detects image-only scans, and validates files against security policies.
   - Computes SHA-256 hashes to prevent duplicate ingestion.
2. **RAG Knowledge Base**:
   - Boundary-aware text chunking with configurable overlap.
   - Local dense embeddings via Sentence Transformers (`all-MiniLM-L6-v2`, 384 dimensions).
   - ChromaDB persistent vector collection with cosine similarity search and project-level tenant isolation.
3. **Multi-Agent Intelligence System**:
   - **Scope & Deliverables Agent**: Identifies project name, scope boundaries, deliverables, milestones, and responsibilities.
   - **Risk Detection & Delivery Forecasting Agent**: Uncovers schedule bottlenecks, technical debt, and dependency gaps.
   - **Blocker & Action Item Agent**: Tracks open blockers, pending architectural decisions, and task execution status.
   - **Central Orchestrator**: Coordinates targeted chunk retrieval and executes agents independently with strict Pydantic validation.
4. **Additional Advanced Modules**:
   - **Transparent Project Health Scoring**: Evaluates 5 dimensions (Schedule, Tasks, Risks, Blockers, Dependencies) with evidence citations and data gap warnings.
   - **Conversational Project Assistant**: Answers team queries grounded strictly in uploaded documents without hallucination.
   - **Documentation Generation Agent**: Generates formal User Stories, Risk Registers, and Action Item reports.
   - **Interactive SaaS Dashboard**: Modern 8-page Streamlit interface with responsive Plotly visualizations.

---

## 3. Key Principles & Guardrails

- **Zero Hallucination Rule**: Deadlines, team assignments, and task statuses are never invented. Unspecified values remain `null`.
- **Untrusted Document Isolation**: Uploaded content is delimited inside `<document_evidence source="...">` XML blocks to prevent prompt injection attacks.
- **Dual Inference Mode**: Works online with Google Gemini (`gemini-2.5-flash`) via the official `google-genai` SDK, and offline with an extractive fallback synthesizer.
