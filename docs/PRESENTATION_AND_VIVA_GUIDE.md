# 🧭 AI Project Intelligence & Risk Advisor
## Official Presentation Script, Architecture Summary & Evaluator Q&A Guide
### Prepared for Infosys Milestone 1 & Milestone 2 Evaluation

---

## Part 1: Project Presentation Deck & Speaker Notes

### Slide 1: Title & Project Overview
* **Project Title:** AI Project Intelligence & Risk Advisor
* **Domain:** Generative AI, Retrieval-Augmented Generation (RAG), Autonomous Multi-Agent Systems
* **Presenter:** Vishakha Pawar
* **Elevator Pitch:** An enterprise-grade AI decision support platform that automatically parses unstructured project documents (PDF, DOCX, CSV, TXT), builds a persistent semantic vector knowledge base, and coordinates specialized AI agents to extract project scope, forecast delivery risks, resolve technical blockers, and monitor delivery health with 100% verifiable document grounding.

---

### Slide 2: The Core Problem & Motivation
* **The Industry Challenge:**
  * Software engineering teams and student project groups struggle with scattered, dense documentation (20+ page SRS, sprint notes, bug trackers).
  * Critical dependencies, scope creep, and architectural blockers are buried in text and frequently missed until deadlines are compromised.
  * Reading and cross-referencing multi-format project documents manually is time-consuming and error-prone.
* **Our Solution:**
  * An automated, zero-hallucination intelligence engine that reads documents, extracts actionable deliverables, identifies grounded failure modes, and answers natural language project queries with page-level citations.

---

### Slide 3: High-Level System Architecture & Tech Stack

```
                                  [ User / Web UI ]
                                          │
                                  [ Streamlit Frontend ]
                                          │
                                  [ FastAPI Backend ]
                                          │
    ┌─────────────────────────────────────┴─────────────────────────────────────┐
    │                                                                           │
[ Document Ingestion ]                                              [ Persistent Storage ]
├── PyMuPDF (PDF Parser)                                            ├── SQLite (Metadata & Audit)
├── python-docx (DOCX Parser)                                       └── ChromaDB (Vector Knowledge Base)
├── pandas (CSV Parser)                                                         │
└── Python Native I/O (TXT)                                                     │
    │                                                                           │
    ▼                                                                           ▼
[ Semantic Chunking (500-1000 chars) ] ──► [ Local Embeddings (all-MiniLM-L6-v2) ]
                                                                                │
                                                                                ▼
                                                                [ Multi-Agent Orchestrator ]
                                                                ├── Scope & Deliverable Agent
                                                                ├── Risk & Delivery Forecast Agent
                                                                ├── Blocker & Action Item Agent
                                                                ├── Health Scoring Engine (5 Dims)
                                                                ├── Documentation Agent (PDF Export)
                                                                └── Conversational AI Assistant
```

* **Core Stack:**
  * **Frontend:** Streamlit with customized SaaS styling and responsive cards.
  * **Backend:** Python 3.12, FastAPI, Pydantic data schemas.
  * **Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional dense vectors, running completely offline).
  * **Vector Database:** ChromaDB with Cosine similarity search.
  * **Relational Storage:** SQLite for metadata, document lineage, and task tracking.
  * **Testing:** Pytest with 24 automated unit and integration tests.

---

### Slide 4: Milestone 1 Deliverables (The RAG Foundation)
1. **Multi-Format Ingestion:** Robust extractors for PDF, DOCX, CSV, and TXT handling corrupted files, empty documents, and duplicate detection via SHA-256 content hashing.
2. **Context-Preserving Chunking:** Recursive text chunking (500–1000 characters) with 100-character overlap to preserve semantic context across sentence boundaries.
3. **Dense Vector Embeddings:** Generated locally using `all-MiniLM-L6-v2` with zero network latency, zero cloud API fees, and absolute data privacy.
4. **Persistent Vector Knowledge Base:** On-disk ChromaDB vector store maintaining project isolation and survival across server restarts.
5. **Semantic Similarity Search:** Top-$k$ Cosine similarity retrieval ranking relevant chunks for queries.

---

### Slide 5: Milestone 2 Deliverables (The Multi-Agent Intelligence Engine)
1. **Scope & Deliverables Agent:** Automatically identifies project title, core objectives, functional modules, delivery phases, and RACI ownership matrix.
2. **Risk Detection & Delivery Forecasting Agent:** Scans for schedule bottlenecks, external API dependencies, and operational risks; computes grounded severity ratings and actionable mitigations.
3. **Blocker & Decision Agent:** Isolates critical impediments, tracks pending architectural decisions, and manages an interactive action items backlog with live status updating (`pending` ➔ `in_progress` ➔ `completed`).
4. **Objective 5-Dimension Health Scoring Engine:** Computes an evidence-based delivery viability score (0–100) across Scope Clarity (25%), Risk Severity (25%), Blocker Impact (20%), Task Progress (15%), and Schedule Reliability (15%).
5. **Conversational AI Project Assistant:** Grounded chatbot providing natural language answers backed by exact document names, chunk IDs, and page numbers.
6. **Production Documentation Generator:** Automatically drafts User Stories with Acceptance Criteria, Risk Registers, Action Item Reports, and Meeting Summaries with direct **1-click PDF download**.

---

### Slide 6: Case Study Demonstration: Coaching Center Management Application
* **Source Document Analyzed:** `Coaching Center Management Application - Detailed Project Study.pdf` (541.5 KB, 38 vector chunks indexed).
* **Key Grounded Findings Extracted:**
  * **Core Objectives:** Reduce attendance marking time to <30 seconds; eliminate errors in mark publication; automate fee receipts.
  * **11 Functional Modules:** Student & Faculty Management, Attendance, Academic Exams, Fee Processing, Parent Portal, etc.
  * **7 Grounded Risks Discovered:**
    * *Faculty Adoption Risk (High):* Teachers finding digital app slower than paper.
    * *External Channel Dependency (Critical):* WhatsApp Business API pricing and policy changes.
    * *Payment Gateway Approval (Critical):* Razorpay/Cashfree merchant verification delays.
  * **4 Pending Architectural Decisions:** Flutter vs React Native; FastAPI vs NestJS; PostgreSQL + Redis queue configuration; localization rollout.
  * **Overall Project Health:** **78/100 (Watch / Moderate Risk)** driven by open third-party integration blockers.

---

### Slide 7: Quality Assurance & Verification
* **24 Automated Test Cases** covering every layer of the application:
  * Fast health & REST API tests.
  * Ingestion edge cases: corrupted PDFs, empty CSVs, unsupported extensions, filename sanitization.
  * Text chunker boundary & overlap verification.
  * Embedding dimensions (384-d) and ChromaDB persistent storage verification.
  * Vector isolation across multiple project IDs.
  * Agent extraction logic & Health Scoring validation.
* **Test Result:** `24 passed in 15.34s` (100% green).

---

## Part 2: Comprehensive Presentation Q&A (Evaluator Viva Guide)

### Category 1: Fundamental Concepts

#### Q1: What is RAG, and why is it superior to fine-tuning for this project?
* **Answer:**  
  *"RAG (Retrieval-Augmented Generation) combines an external knowledge retrieval mechanism with generative AI. Instead of baking facts into static model weights via fine-tuning, RAG retrieves the most semantically relevant document excerpts at query time and supplies them as ground truth.*  
  *For project intelligence, RAG is far superior because: (1) Project documents change continuously, and re-indexing vectors takes seconds whereas fine-tuning takes hours; (2) Fine-tuned models hallucinate, whereas RAG forces answers to cite exact excerpts and page numbers; (3) It allows strict access control and workspace isolation."*

#### Q2: What is an embedding, and why do we need 384 dimensions?
* **Answer:**  
  *"An embedding is a dense mathematical vector (an array of numbers) that captures the semantic meaning of a piece of text. Words and phrases with similar meanings end up close to each other in vector space.*  
  *We use the `all-MiniLM-L6-v2` model, which maps each chunk into a 384-dimensional vector. This dimension size strikes an ideal balance between semantic accuracy and blazing-fast Cosine similarity computation on CPU without requiring an expensive GPU."*

#### Q3: What is Cosine Similarity, and why is it used?
* **Answer:**  
  *"Cosine similarity measures the cosine of the angle between two multi-dimensional vectors. It evaluates directional alignment rather than magnitude, ranging from -1 to 1 (or 0 to 1 for normalized vectors). It is the industry standard for text retrieval because it accurately reflects semantic similarity regardless of slight variations in text length."*

---

### Category 2: Technical Architecture & Design Decisions

#### Q4: Why did you choose ChromaDB over alternatives like FAISS or Pinecone?
* **Answer:**  
  *"Pinecone requires an internet connection, API keys, and cloud subscription, violating our local privacy and zero-cost constraints. FAISS is an in-memory index that requires complex manual code to persist and manage metadata. ChromaDB offers native on-disk persistence, built-in metadata filtering (by document ID, page number, project ID), seamless Python integration, and zero external infrastructure requirements."*

#### Q5: Why is SQLite used alongside ChromaDB?
* **Answer:**  
  *"We follow a hybrid storage architecture: ChromaDB is optimized for high-dimensional vector similarity search, while SQLite is optimized for ACID-compliant relational operations—tracking document metadata, upload timestamps, file sizes, audit logs, and status transitions for action items. This separation of concerns ensures speed, integrity, and scalability."*

#### Q6: How does the document ingestion handle corrupted, unreadable, or empty files?
* **Answer:**  
  *"Every upload passes through a 3-layer validation pipeline: (1) Extension and MIME-type security checks; (2) File size limit validation; (3) Dedicated parser error handling. For example, if a corrupted PDF is uploaded, PyMuPDF catches the parsing exception, marks the document status as `FAILED`, and logs the error in SQLite without crashing the backend or interrupting other concurrent uploads."*

---

### Category 3: Multi-Agent System & Intelligence Pipeline

#### Q7: What is a multi-agent system, and why not use a single prompt?
* **Answer:**  
  *"A single massive prompt asking an LLM to extract scope, detect risks, identify blockers, score health, and write documentation leads to context dilution, hallucinated details, and missed nuances.*  
  *By decomposing the problem into specialized autonomous agents—Scope Agent, Risk Agent, Blocker Agent, and Documentation Agent—each agent operates with a focused prompt, specialized vector queries, and structured output validation. This modularity ensures much higher accuracy, predictability, and independent testability."*

#### Q8: How does the Health Scoring Engine work, and is it a black-box model?
* **Answer:**  
  *"No, it is 100% transparent and objective. It evaluates 5 weighted dimensions: Scope Definition (25%), Risk Severity (25%), Blocker Impact (20%), Task Completion Progress (15%), and Schedule Reliability (15%).*  
  *Each dimension calculates its score from verified database entities (e.g., deducting points for Critical risks or unresolved blockers) and outputs the mathematical score along with transparent explanations and evidence citations."*

#### Q9: How does the Document Generator create official PDFs?
* **Answer:**  
  *"The Documentation Agent first synthesizes grounded markdown using the extracted project knowledge base. When the user requests a download, our backend converts the markdown into flowable HTML and uses PyMuPDF (`fitz.Story`) to render clean, publication-ready multi-page A4 PDFs with corporate headers, footers, and typography directly in memory."*

---

### Category 4: Edge Cases & Real-World Applicability

#### Q10: How do you prevent duplicate documents from wasting vector database space?
* **Answer:**  
  *"During ingestion, the system computes the SHA-256 hash of the uploaded file's binary content and checks SQLite. If an identical document already exists in that project workspace, the system reuses the existing record rather than re-chunking and re-embedding, saving storage and compute."*

#### Q11: How do you isolate documents belonging to different projects?
* **Answer:**  
  *"Every document, chunk, risk, and vector embedding is strictly tagged with a unique `project_id`. When querying ChromaDB or SQLite, all queries include a mandatory `WHERE project_id = ?` filter. This guarantees multi-tenant workspace isolation—documents from Project A can never leak into or influence Project B."*

#### Q12: If an evaluator asks: "Can this system run completely offline without an internet connection?"
* **Answer:**  
  *"Yes. The sentence transformer model (`all-MiniLM-L6-v2`) is cached locally, ChromaDB is hosted on-disk, SQLite runs locally, and PyMuPDF executes natively. The system operates 100% offline with zero cloud dependency."*

---

## Part 3: Live Demonstration Checklist (Step-by-Step)

1. **Step 1: System Overview on Home Page**
   * Show the header banner with `Source Document: Coaching Center Management Application - Detailed Project Study.pdf`.
   * Highlight the **System Specifications & Architecture Guide** expander with its 3 tabs.
   * Point out the executive metric cards: Health (78% Watch), 7 Risks, 3 Blockers, 38 Chunks.

2. **Step 2: Document Management & Ingestion**
   * Switch to `📂 Document Management`.
   * Show the active document card: `541.5 KB`, `INDEXED`, `38 Chunks`.
   * Open `📄 Extracted Text` to show readable raw text and click `🔍 Inspect Vector Chunks` to demonstrate ChromaDB chunking.

3. **Step 3: Scope & RACI Matrix**
   * Click `🎯 Project Scope`.
   * Point out the extracted title, the 11 functional modules, and the 6 delivery phases.

4. **Step 4: Grounded Risk Register**
   * Click `⚠️ Risk Analysis`.
   * Filter by category (e.g., Technical, Dependency) and expand the *WhatsApp Business API* critical risk to show the verbatim document quote and mitigation.

5. **Step 5: Interactive Blockers & Actions**
   * Click `🚧 Blockers & Actions`.
   * Show the pending decisions (Flutter vs React Native).
   * Interactively update an action item status from `pending` to `in_progress` to prove real-time state management.

6. **Step 6: Grounded AI Assistant**
   * Click `💬 AI Project Assistant`.
   * Click the quick-query button *"⚠️ Top risks and solutions?"*.
   * Highlight the assistant's answer and expand the **📚 Source Document Citations** card showing page numbers and similarity scores.

7. **Step 7: Production PDF Generation**
   * Click `📝 Document Generator`.
   * Click **✨ Generate Document** for *User Stories & Acceptance Criteria*.
   * Click **`📄 Download Document as PDF (.pdf)`** and open the downloaded PDF in the browser to showcase the polished formatting.
