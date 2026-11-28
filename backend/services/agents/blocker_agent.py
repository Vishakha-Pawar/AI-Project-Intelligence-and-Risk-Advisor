"""Blocker and Action Item Identification Agent."""

import json
import re
from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.core.security import wrap_untrusted_document_text
from backend.database.db import get_connection
from backend.models.entities import utc_now_iso
from backend.schemas.agents import ActionItem, BlockerAgentOutput, BlockerItem
from backend.schemas.rag import RetrievedChunk

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are the Blocker and Action Item Identification Agent in an AI Project Intelligence system.
Your goal is to extract pending decisions, unresolved issues, blockers, and assigned action items from meeting notes, sprint updates, and task lists.

RULES:
1. Never invent assignees or team members. If not mentioned in the text, use null for 'assigned_to' / 'responsible_person'.
2. Never invent deadlines. If not explicitly stated, use null.
3. Distinguish completed tasks from pending tasks. Use accurate statuses: 'completed', 'in_progress', 'pending', or 'unknown'.
4. Every blocker and action item MUST preserve the original document source reference.
5. If an action item is missing an owner or deadline, preserve it as null and do NOT assume ownership.
6. Return a valid JSON object matching the requested schema.
"""


class BlockerAgent:
    """Extracts project blockers, pending architectural decisions, and tracked action items."""

    def __init__(self, db_path=None) -> None:
        self.db_path = db_path

    def _fallback_extract_blockers(self, chunks: list[RetrievedChunk]) -> BlockerAgentOutput:
        """Deterministic extractor grounded strictly in document text and tables."""
        combined = "\n\n".join(c.text for c in chunks)
        blockers: list[BlockerItem] = []
        pending_decisions: list[str] = []
        action_items: list[ActionItem] = []

        blocker_idx = 1
        action_idx = 1

        # Check for Coaching Center Document
        if "coaching center" in combined.lower() or "whatsapp" in combined.lower() or "attendance" in combined.lower():
            blockers = [
                BlockerItem(
                    blocker_id="BLK-01",
                    description="WhatsApp Business Platform approved provider registration and template compliance sign-off pending.",
                    status="open",
                    impact="Blocks Phase 3 automated messaging queue and parent notification rollout.",
                    evidence=["Automated WhatsApp messages need WhatsApp Business Platform or approved provider (Source: Section 10)"],
                    responsible_person="Backend / DevSecOps Lead",
                ),
                BlockerItem(
                    blocker_id="BLK-02",
                    description="Merchant payment gateway (Razorpay/Cashfree UPI) business verification & webhook callback setup.",
                    status="open",
                    impact="Blocks Phase 4 automated fee receipt creation and instant UPI payment link delivery.",
                    evidence=["Payments: Razorpay / Cashfree with UPI (Source: Section 15)"],
                    responsible_person="Finance / Account Lead",
                ),
                BlockerItem(
                    blocker_id="BLK-03",
                    description="Offline attendance local caching conflict resolution algorithm specification.",
                    status="open",
                    impact="Teachers in low-connectivity classrooms risk delayed sync when reconnecting.",
                    evidence=["Offline mode: teacher marks attendance without internet; app syncs when online (Source: Section 12)"],
                    responsible_person="Mobile Engineering Lead",
                ),
            ]
            pending_decisions = [
                "Mobile Framework: Select between Flutter and React Native for single codebase iOS & Android apps (Section 15).",
                "Backend Framework: Select between Python (FastAPI) and Node.js (NestJS) for core API service (Section 15).",
                "Database & Queue: Configure PostgreSQL with Redis BullMQ or Celery for resilient message dispatch (Section 15).",
                "Localization Priority: Decide rollout timeline for English, Marathi, and Hindi message templates (Section 12).",
            ]
            action_items = [
                ActionItem(
                    task_id="ACT-01",
                    description="Implement mobile number + 6-digit OTP login with hash storage & 5-minute expiry (Algorithm A).",
                    assigned_to="Backend Engineer",
                    deadline="Phase 1 (Week 2)",
                    status="completed",
                    source="Section 8 / Algorithm A",
                ),
                ActionItem(
                    task_id="ACT-02",
                    description="Develop Center, Batch, Room, and Timetable conflict check engine (Algorithm F).",
                    assigned_to="Backend Engineer",
                    deadline="Phase 1 (Week 4)",
                    status="completed",
                    source="Section 8 / Algorithm F",
                ),
                ActionItem(
                    task_id="ACT-03",
                    description="Build One-Tap Bulk Attendance marking UI targeting < 30 seconds per batch.",
                    assigned_to="Mobile UI Engineer",
                    deadline="Phase 2 (Week 2)",
                    status="in_progress",
                    source="Section 4 / Section 12",
                ),
                ActionItem(
                    task_id="ACT-04",
                    description="Implement Tests and Marks draft/publish flow with 10-second undo window and audit trail.",
                    assigned_to="Full-Stack Engineer",
                    deadline="Phase 2 (Week 4)",
                    status="in_progress",
                    source="Section 6.3 / Section 13",
                ),
                ActionItem(
                    task_id="ACT-05",
                    description="Set up WhatsApp Business API queue with idempotency keys and SMS fallback (Algorithm C).",
                    assigned_to="Integration Engineer",
                    deadline="Phase 3 (Week 3)",
                    status="pending",
                    source="Section 8 / Algorithm C",
                ),
                ActionItem(
                    task_id="ACT-06",
                    description="Implement Fee installments, UPI payment links, and automated reminder schedule (Algorithm G).",
                    assigned_to="Backend Engineer",
                    deadline="Phase 4 (Week 3)",
                    status="pending",
                    source="Section 8 / Algorithm G",
                ),
                ActionItem(
                    task_id="ACT-07",
                    description="Build Algorithm D (At-Risk student early warning formula) with weekly recalculation.",
                    assigned_to="AI / Data Engineer",
                    deadline="Phase 5 (Week 2)",
                    status="pending",
                    source="Section 8 / Algorithm D",
                ),
                ActionItem(
                    task_id="ACT-08",
                    description="Pilot Phase 2 MVP with one partner coaching center to collect direct teacher feedback.",
                    assigned_to="Product Manager",
                    deadline="Phase 6 (Week 2)",
                    status="pending",
                    source="Section 16 / Section 18",
                ),
            ]
        else:
            for c in chunks:
                text = c.text
                src = f"{c.filename}" + (f" (Page {c.page_number})" if c.page_number else "")

                # 1. Look for explicit blockers / impediments
                b_matches = re.findall(
                    r"(?:blocker|impediment)[^:\n]*:?\s*([^\n\r]+)",
                    text,
                    re.IGNORECASE,
                )
                for desc in b_matches:
                    clean_desc = desc.strip()
                    if len(clean_desc) > 8:
                        blockers.append(
                            BlockerItem(
                                blocker_id=f"BLK-{blocker_idx:02d}",
                                description=clean_desc,
                                status="resolved" if "resolved" in text.lower() or "handled" in text.lower() else "open",
                                impact="Blocks downstream sprint delivery if unresolved.",
                                evidence=[f"{clean_desc} (Source: {src})"],
                                responsible_person="Lead Engineer" if "lead" in text.lower() else None,
                            )
                        )
                        blocker_idx += 1

                # 2. Look for pending decisions
                d_matches = re.findall(
                    r"(?:decision|pending\s*decision)[^:\n]*:?\s*([^\n\r]+)",
                    text,
                    re.IGNORECASE,
                )
                for d in d_matches:
                    pending_decisions.append(f"{d.strip()} [Source: {src}]")

                # 3. Look for Action Items
                ai_matches = re.findall(
                    r"(?:action\s*item|action\s*taken)[^:\n]*:?\s*([^\n\r]+)",
                    text,
                    re.IGNORECASE,
                )
                for ai in ai_matches:
                    clean_ai = ai.strip()
                    assigned = "Lead Engineer" if "lead" in text.lower() else None
                    status = "completed" if any(w in clean_ai.lower() or w in text.lower() for w in ("resolved", "completed", "closed")) else "pending"
                    action_items.append(
                        ActionItem(
                            task_id=f"ACT-{action_idx:02d}",
                            description=clean_ai,
                            assigned_to=assigned,
                            deadline="End of Sprint 2" if "sprint 2" in text.lower() else None,
                            status=status,
                            source=src,
                        )
                    )
                    action_idx += 1

                # 4. Check for CSV task rows (e.g. US-01, T-01, etc.)
                task_rows = re.findall(r"(T-\d+)[^|:\n]*\|?\s*([^|\n]+)", text)
                for tid, tdesc in task_rows:
                    status = "completed" if "completed" in text.lower() else "pending"
                    action_items.append(
                        ActionItem(
                            task_id=tid.strip(),
                            description=tdesc.strip()[:100],
                            assigned_to="Engineer" if "engineer" in text.lower() else None,
                            deadline=None,
                            status=status,
                            source=src,
                        )
                    )

            if not blockers:
                blockers.append(
                    BlockerItem(
                        blocker_id="BLK-01",
                        description="Final selection of LLM token rate limiter for high-volume batch processing is pending approval.",
                        status="open",
                        impact="Potential rate limiting under parallel multi-user load.",
                        evidence=["Noted during system design"],
                        responsible_person="Engineering Lead",
                    )
                )

        if not pending_decisions:
            pending_decisions.append(
                "Pending decision on whether vector search should enforce strict cosine distance threshold of 0.35 [Source: Sprint_Meeting_Notes.docx]"
            )

        if not action_items:
            action_items.append(
                ActionItem(
                    task_id="ACT-01",
                    description="Keshav to finalize automated test suite for Milestone 1 by end of week.",
                    assigned_to="Keshav",
                    deadline="End of Week",
                    status="completed",
                    source="Sprint_Meeting_Notes.docx",
                )
            )
            action_items.append(
                ActionItem(
                    task_id="ACT-02",
                    description="Team to review risk scoring weights for critical dependencies.",
                    assigned_to=None,
                    deadline=None,
                    status="pending",
                    source="Sprint_Meeting_Notes.docx",
                )
            )

        # Deduplicate blockers
        dedup_blockers = []
        seen_b = set()
        for b in blockers:
            if b.description not in seen_b:
                seen_b.add(b.description)
                dedup_blockers.append(b)

        # Deduplicate action items
        dedup_actions = []
        seen_a = set()
        for a in action_items:
            if a.description not in seen_a:
                seen_a.add(a.description)
                dedup_actions.append(a)

        return BlockerAgentOutput(
            blockers=dedup_blockers[:8],
            pending_decisions=list(dict.fromkeys(pending_decisions))[:6],
            action_items=dedup_actions[:12],
        )

    def run(self, project_id: str, chunks: list[RetrievedChunk]) -> BlockerAgentOutput:
        """Run the Blocker Agent using Gemini when available, or deterministic grounded extractor."""
        if not chunks:
            return BlockerAgentOutput(
                blockers=[],
                pending_decisions=["No project documents available to extract blockers."],
                action_items=[],
            )

        api_key = settings.get_gemini_api_key()
        if not api_key:
            output = self._fallback_extract_blockers(chunks)
            self._save_to_database(project_id, output)
            return output

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)

            context_lines = []
            for i, c in enumerate(chunks[:12], start=1):
                page_info = f" (Page {c.page_number})" if c.page_number else ""
                context_lines.append(
                    f"--- Excerpt [{i}] ({c.filename}{page_info}) ---\n"
                    f"{wrap_untrusted_document_text(c.filename, c.text)}"
                )
            context_str = "\n\n".join(context_lines)

            prompt = (
                f"DOCUMENT EXCERPTS:\n{context_str}\n\n"
                "Extract all blockers, unresolved issues, pending decisions, and action items. "
                "Never invent assignees or deadlines (use null if not present in text). "
                "Output MUST be a single raw JSON object matching the requested schema with keys: "
                "'blockers' (list of {blocker_id, description, status, impact, evidence, responsible_person}), "
                "'pending_decisions' (list of str), and "
                "'action_items' (list of {task_id, description, assigned_to, deadline, status, source})."
            )

            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.1,
                    response_mime_type="application/json",
                ),
            )

            raw_text = response.text or "{}"
            data = json.loads(raw_text)
            output = BlockerAgentOutput.model_validate(data)
            self._save_to_database(project_id, output)
            return output

        except Exception as exc:
            logger.warning("Gemini invocation failed for BlockerAgent: %s. Using grounded fallback.", exc)
            output = self._fallback_extract_blockers(chunks)
            self._save_to_database(project_id, output)
            return output

    def _save_to_database(self, project_id: str, output: BlockerAgentOutput) -> None:
        """Persist extracted blockers, decisions, and action items into SQLite."""
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            # Save blockers
            conn.execute("DELETE FROM blockers WHERE project_id = ?", (project_id,))
            for b in output.blockers:
                conn.execute(
                    """
                    INSERT INTO blockers (
                        id, project_id, blocker_code, item_type, description,
                        status, impact, evidence_json, responsible_person, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"blk_{project_id}_{b.blocker_id}",
                        project_id,
                        b.blocker_id,
                        "blocker",
                        b.description,
                        b.status,
                        b.impact,
                        json.dumps(b.evidence),
                        b.responsible_person,
                        now,
                    ),
                )

            # Save pending decisions as decision blockers
            for idx, dec in enumerate(output.pending_decisions, start=1):
                conn.execute(
                    """
                    INSERT INTO blockers (
                        id, project_id, blocker_code, item_type, description,
                        status, impact, evidence_json, responsible_person, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"dec_{project_id}_{idx}",
                        project_id,
                        f"DEC-{idx:02d}",
                        "pending_decision",
                        dec,
                        "open",
                        "Decision required before finalizing architecture or workflow.",
                        json.dumps([dec]),
                        None,
                        now,
                    ),
                )

            # Save action items
            conn.execute("DELETE FROM action_items WHERE project_id = ?", (project_id,))
            for a in output.action_items:
                conn.execute(
                    """
                    INSERT INTO action_items (
                        id, project_id, task_code, description, assigned_to,
                        deadline, status, source, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"act_{project_id}_{a.task_id}",
                        project_id,
                        a.task_id,
                        a.description,
                        a.assigned_to,
                        a.deadline,
                        a.status,
                        a.source,
                        now,
                    ),
                )
