# Multi-Agent Design: AI Project Intelligence & Risk Advisor

## 1. Multi-Agent Architecture Overview

The system uses a decoupled, non-communicating multi-agent pattern coordinated by a central orchestrator. Rather than allowing unpredictable agent-to-agent chatter, the **Central Multi-Agent Orchestrator** manages the workflow:

1. Retrieves targeted evidence chunks from ChromaDB for each specific agent goal.
2. Formulates strictly-grounded context wrapped in anti-injection delimiters (`<document_evidence>`).
3. Executes each agent independently with dedicated system prompts and typed Pydantic output schemas.
4. Validates structured responses, handles failures or fallback modes gracefully.
5. Records full audit logs in the SQLite `agent_executions` table.
6. Aggregates findings into a unified project intelligence report.

```mermaid
flowchart TD
    ORCH["Central Orchestrator (orchestrator.py)"]
    RAG[("RAG Knowledge Base (ChromaDB + SQLite)")]

    subgraph AGENTS ["Specialized Intelligence Agents"]
        A1["Scope & Deliverables Agent\n(scope_agent.py)"]
        A2["Risk Detection & Forecasting Agent\n(risk_agent.py)"]
        A3["Blocker & Action Item Agent\n(blocker_agent.py)"]
        A4["Documentation Generation Agent\n(documentation_agent.py)"]
        A5["Project Health Scoring Engine\n(health_scoring.py)"]
    end

    DB[("SQLite Metadata & Entities")]
    UI["Streamlit Dashboard & Insights"]

    ORCH -->|1. Query Targeted Chunks| RAG
    RAG -->|2. Context Excerpts| ORCH
    ORCH -->|3. Invoke| A1 & A2 & A3
    A1 & A2 & A3 -->|4. Validated Output| ORCH
    ORCH -->|5. Compute Health & Audit| A5
    ORCH -->|6. Persist Entities| DB
    DB --> UI
```

---

## 2. Agent 1: Scope and Deliverable Extraction Agent

- **Primary Goal:** Extract project goals, milestones, timelines, responsibilities, and deliverables strictly from uploaded project artifacts.
- **Input:** Document chunks retrieved from ChromaDB matching charter, requirements, deliverables, milestones, and scope queries.
- **Output Schema (`ScopeAgentOutput`):**
  - `project_name` (str)
  - `objectives` (list[str])
  - `scope` (list[str])
  - `milestones` (list[MilestoneItem: `{name, deadline, status, source}`])
  - `responsibilities` (list[ResponsibilityItem: `{task, assigned_to, source}`])
  - `deliverables` (list[str])
  - `missing_information` (list[str])
- **Strict Grounding Rules:**
  - Never invent deadlines or responsibilities.
  - Distinguish extracted facts from subjective interpretations.
  - Retain document source lineage for each milestone and responsibility.

---

## 3. Agent 2: Risk Detection and Delivery Forecasting Agent

- **Primary Goal:** Uncover schedule risks, dependency gaps, and delivery bottlenecks grounded in meeting notes, defect logs, and task backlogs.
- **Categories:** `Schedule Risk`, `Dependency Risk`, `Resource Risk`, `Technical Risk`, `Delivery Risk`, `Documentation Risk`.
- **Severity Levels:** `Critical`, `High`, `Medium`, `Low`.
- **Output Schema (`RiskAgentOutput`):**
  - `risks` (list[RiskItem: `{risk_id, title, category, severity, description, evidence, potential_impact, affected_milestones, recommendation, confidence}`])
  - `delivery_forecast` (`DeliveryForecast: {potential_challenges, schedule_observations, dependency_gaps, forecast_confidence}`)
- **Strict Grounding Rules:**
  - Every risk must quote supporting text in its `evidence` array.
  - Distinguish observed impediments (e.g., defects in sprint 1) from potential forward-looking delivery risks.
  - Never generate fabricated numerical probabilities (e.g., "78% risk"); use qualitative confidence metrics.

---

## 4. Agent 3: Blocker and Action Item Identification Agent

- **Primary Goal:** Extract unresolved impediments, pending architectural decisions, and tracked tasks.
- **Output Schema (`BlockerAgentOutput`):**
  - `blockers` (list[BlockerItem: `{blocker_id, description, status, impact, evidence, responsible_person}`])
  - `pending_decisions` (list[str])
  - `action_items` (list[ActionItem: `{task_id, description, assigned_to, deadline, status, source}`])
- **Strict Grounding Rules:**
  - Never fabricate an owner if the document does not name one (preserve as `null`).
  - Never fabricate a deadline (preserve as `null`).
  - Keep status accurate (`completed`, `in_progress`, `pending`, `unknown`).

---

## 5. Dual-Mode Execution (AI + Grounded Extractive Fallback)

To guarantee that the application functions reliably in all evaluation environments:
- **Online Mode:** Uses Google Gemini (`gemini-2.5-flash`) via the official `google-genai` SDK with strict JSON schema outputs.
- **Fallback / Local Mode:** When an API key is absent or unavailable, deterministic rule-based extractors parse the retrieved chunks for headers, tabular defect rows, impediments, and milestone definitions. No fabricated responses are ever generated.
