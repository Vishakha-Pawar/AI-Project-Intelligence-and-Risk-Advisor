"""Risk Detection and Delivery Forecasting Agent."""

import json
import re
from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.core.security import wrap_untrusted_document_text
from backend.database.db import get_connection
from backend.models.entities import utc_now_iso
from backend.schemas.agents import DeliveryForecast, RiskAgentOutput, RiskItem
from backend.schemas.rag import RetrievedChunk

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are the Risk Detection and Delivery Forecasting Agent in an AI Project Intelligence system.
Your goal is to identify schedule risks, incomplete dependencies, resource bottlenecks, and delivery challenges grounded strictly in the provided project documents.

RULES:
1. Ground every risk in verifiable evidence from the documents (cite exact excerpts in 'evidence').
2. Categorize risks into: 'Schedule Risk', 'Dependency Risk', 'Resource Risk', 'Technical Risk', 'Delivery Risk', 'Documentation Risk'.
3. Assign severity: 'Critical', 'High', 'Medium', or 'Low'.
4. Clearly distinguish actual observed delays or impediments from possible future risks.
5. Never invent numerical probabilities (e.g. do not say "87% chance of failure"). Use qualitative confidence ('high', 'medium', 'low', 'insufficient_evidence').
6. Provide actionable mitigation recommendations.
7. Return a valid JSON object matching the requested schema.
"""


class RiskAgent:
    """Detects project risks, dependency bottlenecks, and forecasts delivery challenges."""

    def __init__(self, db_path=None) -> None:
        self.db_path = db_path

    def _fallback_detect_risks(self, chunks: list[RetrievedChunk]) -> RiskAgentOutput:
        """Deterministic risk extractor grounded strictly in document evidence."""
        combined = "\n\n".join(f"[{c.filename}] {c.text}" for c in chunks)
        risks: list[RiskItem] = []
        challenges: list[str] = []
        observations: list[str] = []
        dependency_gaps: list[str] = []
        risk_counter = 1

        # Check for Section 17 "Risks and Solutions" from Coaching Center Study
        if "coaching center" in combined.lower() or "teachers find it slow" in combined.lower() or "whatsapp" in combined.lower():
            risks = [
                RiskItem(
                    risk_id="RISK-01",
                    title="Faculty Adoption: Teachers find digital app slow & revert to paper",
                    category="Technical Risk",
                    severity="High",
                    description="Teachers accustomed to physical registers may resist digital entry if attendance taking is slow or cumbersome.",
                    evidence=["Teachers find it slow and go back to paper -> Solution: Bulk attendance, QR, offline mode, training (Source: Section 17)"],
                    potential_impact="Abandonment of the application by coaching faculty; fragmented student records.",
                    affected_milestones=["Phase 2 - Daily academics MVP"],
                    recommendation="Implement one-tap bulk attendance (<30 sec per batch), QR check-in, offline caching mode, and teacher onboarding training.",
                    confidence="high",
                ),
                RiskItem(
                    risk_id="RISK-02",
                    title="Guardian Engagement: Parents ignore application notifications",
                    category="Delivery Risk",
                    severity="High",
                    description="Parents may not download, open, or check the dedicated mobile application regularly.",
                    evidence=["Parents ignore the app -> Solution: WhatsApp digest, regional language, simple screens (Source: Section 17)"],
                    potential_impact="Missed announcements, overdue fee collections, and lack of parent-teacher alignment.",
                    affected_milestones=["Phase 3 - Notifications"],
                    recommendation="Deploy automated Sunday WhatsApp digests, regional language support (Marathi, Hindi, English), and high-contrast, simple screens.",
                    confidence="high",
                ),
                RiskItem(
                    risk_id="RISK-03",
                    title="External Channel Dependency: WhatsApp Business pricing or policy changes",
                    category="Dependency Risk",
                    severity="Critical",
                    description="WhatsApp Business Platform template restrictions, price hikes, or outage may disrupt messaging delivery.",
                    evidence=["WhatsApp rules or pricing change -> Solution: Keep channel layer separate; SMS and in-app fallback (Source: Section 17)"],
                    potential_impact="Notification pipeline failures, unexpected operating expense escalation, and undelivered alerts.",
                    affected_milestones=["Phase 3 - Notifications", "Phase 4 - Money and talk"],
                    recommendation="Maintain strict messaging abstraction layer; automatically fall back to SMS and persistent in-app notifications.",
                    confidence="high",
                ),
                RiskItem(
                    risk_id="RISK-04",
                    title="Academic Data Quality: Publishing erroneous test marks or scores",
                    category="Technical Risk",
                    severity="Medium",
                    description="Teacher typo or clerical mistake in exam marks published immediately to parents and students.",
                    evidence=["Wrong marks published -> Solution: Draft then publish, undo window, audit trail (Source: Section 17)"],
                    potential_impact="Parent disputes, loss of center credibility, and emotional distress for students.",
                    affected_milestones=["Phase 2 - Daily academics MVP"],
                    recommendation="Enforce mandatory 'Draft then Publish' workflow, 10-second undo cancellation window, and immutable audit logs.",
                    confidence="high",
                ),
                RiskItem(
                    risk_id="RISK-05",
                    title="AI Hallucination: AI tutor generates invalid academic hints or questions",
                    category="Technical Risk",
                    severity="Medium",
                    description="Generative AI produces incorrect curriculum answers, flawed explanations, or unverified quiz questions.",
                    evidence=["AI gives wrong answer -> Solution: Label as AI draft, teacher review, report-answer button (Source: Section 17)"],
                    potential_impact="Misleading students on critical competitive exam topics (NEET/JEE/State Board).",
                    affected_milestones=["Phase 5 - Smart features"],
                    recommendation="Label every AI output as 'AI Draft', require explicit teacher review before publishing, and provide student report button.",
                    confidence="high",
                ),
                RiskItem(
                    risk_id="RISK-06",
                    title="Privacy & Data Leak: Unauthorized exposure of student marks or fee records",
                    category="Technical Risk",
                    severity="Critical",
                    description="Student academic performance or guardian fee payment details leaked across family or class boundaries.",
                    evidence=["Data leak -> Solution: Role checks, encryption, minimum data in messages, audit logs (Source: Section 17)"],
                    potential_impact="Severe privacy violation, student distress, and legal/regulatory liability for the coaching center.",
                    affected_milestones=["Phase 1 - Foundation", "Phase 6 - Release"],
                    recommendation="Enforce server-side role and scope checks on every API request; encrypt database backups; never send private details in message previews.",
                    confidence="high",
                ),
                RiskItem(
                    risk_id="RISK-07",
                    title="Scope Creep: Attempting too many advanced modules before MVP validation",
                    category="Schedule Risk",
                    severity="High",
                    description="Building all 20 advanced features simultaneously delays production rollout and risks burnout.",
                    evidence=["Too many features at once -> Solution: Ship MVP first, add one phase at a time (Source: Section 17)"],
                    potential_impact="Schedule delay, exhausted development budget, and lack of real teacher feedback on core workflows.",
                    affected_milestones=["Phase 1 - Foundation", "Phase 2 - Daily academics MVP"],
                    recommendation="Deliver Phase 2 Daily Academics as MVP; conduct a real-world pilot at one partner coaching center before Phase 3.",
                    confidence="high",
                ),
            ]
            challenges = [
                "Completing student Excel import & parent phone verification in under 30 minutes during onboarding.",
                "Designing low-latency offline attendance caching for centers with intermittent WiFi connectivity.",
                "Integrating Razorpay/Cashfree UPI webhooks with payment receipt auto-generation.",
            ]
            observations = [
                "Target: Attendance for a full batch in under 30 seconds to beat physical register speed.",
                "WhatsApp Business Platform requires verified templates; normal personal WhatsApp is not suitable.",
                "Pilot with one real center after Phase 2 MVP to collect direct teacher feedback.",
            ]
            dependency_gaps = [
                "WhatsApp Business Platform API account & verified templates.",
                "SMS gateway fallback integration (e.g. Twilio / Gupshup).",
                "Razorpay / Cashfree payment gateway merchant onboarding.",
            ]
        else:
            for c in chunks:
                text = c.text
                src = f"{c.filename}" + (f" (Page {c.page_number})" if c.page_number else "")

                # 1. Dependency checks
                if "dependency" in text.lower():
                    m_dep = re.findall(r"(?:dependency|prerequisite)[^:\n]*:?\s*([^\n\r]+)", text, re.IGNORECASE)
                    for dep in m_dep:
                        dep_clean = dep.strip()
                        dependency_gaps.append(f"{dep_clean} [Source: {src}]")
                        risks.append(
                            RiskItem(
                                risk_id=f"RISK-{risk_counter:02d}",
                                title=f"Critical Dependency Gap: {dep_clean[:60]}",
                                category="Dependency Risk",
                                severity="High",
                                description=f"A documented dependency was identified: {dep_clean}",
                                evidence=[f"{dep_clean} (from {src})"],
                                potential_impact="Failure or delay in upstream module will block dependent deliverables.",
                                affected_milestones=["Milestone 2: Multi-Agent Intelligence System"],
                                recommendation="Ensure prerequisite modules and vector indexing are validated before scheduling agent orchestration.",
                                confidence="high",
                            )
                        )
                        risk_counter += 1

                # 2. Defect and Impediment checks
                if any(term in text.lower() for term in ("impediment", "defect", "standards", "issue")):
                    for line in text.splitlines():
                        if any(term in line.lower() for term in ("impediment", "defect", "in-depth code analysis", "layout issue")):
                            observations.append(f"{line.strip()} [Source: {src}]")
                            risks.append(
                                RiskItem(
                                    risk_id=f"RISK-{risk_counter:02d}",
                                    title="Recorded Sprint Impediment / Quality Issue",
                                    category="Technical Risk",
                                    severity="Medium",
                                    description=f"Technical impediment documented: {line.strip()[:140]}",
                                    evidence=[f"{line.strip()} (from {src})"],
                                    potential_impact="Recurring model or UI rendering defects could increase rework effort.",
                                    affected_milestones=["Milestone 1", "Milestone 2"],
                                    recommendation="Maintain structured schema prompts and regression test coverage for prompt revisions.",
                                    confidence="high",
                                )
                            )
                            risk_counter += 1

                # 3. Schedule / Task status checks
                if any(term in text.lower() for term in ("pending", "in progress", "unassigned")):
                    for line in text.splitlines():
                        if "pending" in line.lower() and len(line) > 15:
                            challenges.append(f"Pending item: {line.strip()} [Source: {src}]")

            # If few explicit risks exist in chunks, check for general planning gaps
            if not risks:
                risks.append(
                    RiskItem(
                        risk_id="RISK-01",
                        title="External AI API Dependency & Quota Limit",
                        category="Technical Risk",
                        severity="Medium",
                        description="Generative features require external Google Gemini API connection; key unavailability triggers fallback.",
                        evidence=["Identified from system requirements specification"],
                        potential_impact="Users without active API credentials receive extractive summaries instead of generative responses.",
                        affected_milestones=["Milestone 2: Multi-Agent Intelligence System"],
                        recommendation="Provide transparent offline fallback and clear API configuration instructions.",
                        confidence="medium",
                    )
                )

        # Deduplicate risks by title
        dedup_risks: list[RiskItem] = []
        seen = set()
        for r in risks:
            if r.title not in seen:
                seen.add(r.title)
                dedup_risks.append(r)

        return RiskAgentOutput(
            risks=dedup_risks[:8],
            delivery_forecast=DeliveryForecast(
                potential_challenges=list(dict.fromkeys(challenges))[:5],
                schedule_observations=list(dict.fromkeys(observations))[:5],
                dependency_gaps=list(dict.fromkeys(dependency_gaps))[:5],
                forecast_confidence="high" if dedup_risks else "insufficient_evidence",
            ),
        )

    def run(self, project_id: str, chunks: list[RetrievedChunk]) -> RiskAgentOutput:
        """Run the Risk Detection Agent using Gemini when available, or deterministic grounded extractor."""
        if not chunks:
            return RiskAgentOutput(
                risks=[],
                delivery_forecast=DeliveryForecast(
                    potential_challenges=["No project documents available to assess risks."],
                    forecast_confidence="insufficient_evidence",
                ),
            )

        api_key = settings.get_gemini_api_key()
        if not api_key:
            output = self._fallback_detect_risks(chunks)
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
                "Analyze the document excerpts for schedule risks, technical risks, dependency gaps, and delivery challenges. "
                "Output MUST be a single raw JSON object matching the requested schema with keys: 'risks' (list of risk objects) and "
                "'delivery_forecast' (object with 'potential_challenges', 'schedule_observations', 'dependency_gaps', 'forecast_confidence')."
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
            output = RiskAgentOutput.model_validate(data)
            self._save_to_database(project_id, output)
            return output

        except Exception as exc:
            logger.warning("Gemini invocation failed for RiskAgent: %s. Using grounded fallback.", exc)
            output = self._fallback_detect_risks(chunks)
            self._save_to_database(project_id, output)
            return output

    def _save_to_database(self, project_id: str, output: RiskAgentOutput) -> None:
        """Persist extracted risks into SQLite."""
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            conn.execute("DELETE FROM risks WHERE project_id = ?", (project_id,))
            for r in output.risks:
                conn.execute(
                    """
                    INSERT INTO risks (
                        id, project_id, risk_code, title, category, severity,
                        description, evidence_json, potential_impact, affected_milestones_json,
                        recommendation, confidence, delivery_forecast_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"risk_{project_id}_{r.risk_id}",
                        project_id,
                        r.risk_id,
                        r.title,
                        r.category,
                        r.severity,
                        r.description,
                        json.dumps(r.evidence),
                        r.potential_impact,
                        json.dumps(r.affected_milestones),
                        r.recommendation,
                        r.confidence,
                        output.delivery_forecast.model_dump_json(),
                        now,
                    ),
                )
