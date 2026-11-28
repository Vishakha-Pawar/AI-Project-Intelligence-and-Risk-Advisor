# Fundamentals Guide: AI Project Intelligence & Risk Advisor

This document explains the foundational concepts behind the **AI Project Intelligence & Risk Advisor** in simple, beginner-friendly terms.

---

## 1. What is RAG (Retrieval-Augmented Generation)?

Large Language Models (LLMs) are trained on general internet data up to a fixed cutoff date. They do not know about your private company proposals, team meeting notes, sprint defect spreadsheets, or project specifications.

If you simply ask an AI about your project, it either:
- Admits it does not know, or
- **Hallucinates** (invents plausible-sounding dates, owners, and risks).

**RAG (Retrieval-Augmented Generation)** solves this:
1. **Retrieve**: When a user or system asks a question, we first search a database of your uploaded project documents for the most relevant excerpts.
2. **Augment**: We inject those exact excerpts into the prompt as factual context.
3. **Generate**: The AI responds using *only* the retrieved excerpts as its grounded knowledge source.

In Milestone 1, we build the critical **Retrieval** foundation: extracting text, dividing it into chunks, calculating vector embeddings, storing them in a persistent vector database, and retrieving them via semantic similarity.

---

## 2. How Does a RAG Architecture Work?

The RAG workflow consists of two main pipelines:

### A. Ingestion Pipeline (When documents are uploaded)
1. **Upload**: The user uploads files (PDF, DOCX, CSV, TXT).
2. **Text Extraction**: Specialized parsers extract raw text and preserve page numbers.
3. **Chunking**: Long texts are split into smaller, overlapping segments (e.g., 800 characters with 150-character overlap) so that semantic context is preserved without exceeding token limits.
4. **Embedding Generation**: An embedding model converts each text chunk into a high-dimensional mathematical vector (a list of numbers).
5. **Vector Indexing**: Vectors and their metadata are stored in a persistent vector database (ChromaDB) and relational metadata store (SQLite).

### B. Retrieval Pipeline (When a query is asked)
1. **Query Embedding**: The user's search query is converted into an embedding using the exact same model.
2. **Similarity Search**: The vector database computes the mathematical distance (e.g., cosine similarity) between the query vector and all stored document vectors.
3. **Filtering**: Results are strictly filtered by `project_id` so documents from Project A never leak into Project B.
4. **Ranked Excerpts**: The system returns the top-$K$ most relevant document chunks with source filenames and page citations.

---

## 3. What are Embeddings and Why are They Needed?

Computers cannot inherently understand the conceptual meaning of words—they only see characters. Traditional keyword search (like `Ctrl+F`) looks for exact word matches. If a user searches for *"delivery delays"*, keyword search will miss a sentence that says *"schedule slippage occurred in sprint 2"*, even though both mean the same thing.

An **embedding** is a vector (a list of numbers, such as 384 floating-point values) that represents the semantic meaning of a piece of text in high-dimensional space:
- Text snippets with similar meanings are mapped close together in this mathematical space.
- Unrelated snippets are mapped far apart.

In this project, we use `all-MiniLM-L6-v2` via Sentence Transformers:
- It produces a 384-dimensional vector for any text chunk.
- It runs completely locally on your machine without external API costs, latency, or privacy concerns.

---

## 4. What are Vector Databases?

Traditional relational databases (like MySQL, PostgreSQL, or SQLite) are optimized for exact matches, numbers, dates, and foreign-key joins. They cannot efficiently search for "the 5 sentences most mathematically similar to this query vector" across thousands of dimensions.

A **vector database** (such as **ChromaDB**) is specifically engineered to:
- Store millions of high-dimensional vectors.
- Index them using approximate nearest neighbor algorithms (like HNSW - Hierarchical Navigable Small World graphs).
- Execute sub-millisecond similarity queries using cosine distance or dot products.
- Attach metadata (such as `project_id`, `filename`, `page_number`) to filter searches.

In this project, ChromaDB runs locally in **persistent mode** (`./storage/chroma`), meaning all indexed vectors remain saved across application restarts.

---

## 5. What Does Multi-Agent Architecture Mean?

In software development, complex tasks are rarely handled by a single person doing everything at once. Instead, roles are specialized: a project manager tracks milestones, a QA lead identifies defects, and a scrum master resolves impediments.

Similarly, in an AI system:
- Rather than asking one massive, confusing prompt to extract everything, a **Multi-Agent Architecture** uses specialized, independent agents.
- Each agent has a focused responsibility, dedicated system prompt, and strict output schema:
  1. *Scope & Deliverables Agent*: Identifies project goals, milestones, and timelines.
  2. *Risk Detection & Forecasting Agent*: Identifies schedule bottlenecks and dependencies.
  3. *Blocker & Action Item Agent*: Tracks open issues and assigned tasks.
- A **Central Orchestrator** retrieves relevant evidence from the RAG pipeline and dispatches it to the appropriate agent.

*(Note: In accordance with Milestone 1 requirements, the multi-agent system is designed and prepared in architecture documentation, but not executed until Milestone 2.)*

---

## 6. Project Management Concepts Relevant to this Project

- **SRS (Software Requirements Specification)**: Formal document outlining functional and non-functional requirements, project scope, and system boundaries.
- **Sprint / Iteration**: A fixed timebox (usually 1-2 weeks) in agile software development during which a team completes a set of backlog items.
- **Milestone**: A significant checkpoint or major deliverable marking progress toward the project's completion.
- **Impediment / Blocker**: An issue or obstacle that prevents a team member from proceeding with their planned work.
- **Action Item**: A discrete, assignable task resulting from a meeting or decision, ideally with an owner and target completion date.
- **Defect / Bug**: An error or flaw in software preventing it from behaving according to specification.
