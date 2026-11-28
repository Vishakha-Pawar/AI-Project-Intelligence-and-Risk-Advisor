"""Conversational Project Intelligence Assistant grounded in RAG pipeline."""

import json
import uuid
from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.core.security import wrap_untrusted_document_text
from backend.database.db import get_connection
from backend.models.entities import utc_now_iso
from backend.schemas.insights import ChatMessageResponse, ChatReplyResponse, ChatSource
from backend.services.rag.rag_service import RAGService

logger = get_logger(__name__)

CHAT_SYSTEM_INSTRUCTION = """You are the AI Project Intelligence & Risk Advisor conversational assistant.
Your job is to answer team questions regarding project status, risks, blockers, deliverables, timelines, and responsibilities.

CRITICAL RULES:
1. Answer the question STRICTLY based on the provided document excerpts.
2. Never invent project deadlines, team member responsibilities, task completion statuses, or project facts.
3. If the provided excerpts do not contain enough information to answer, state clearly:
   "Sufficient information was not found in the uploaded project documents to answer this question."
4. Always cite your sources explicitly in your response using the [Source: filename (Page X)] format.
5. Provide actionable, concise, and professional responses tailored for software development teams.
"""


class ConversationalAssistantService:
    """Manages conversational project queries, RAG context injection, and conversation history."""

    def __init__(self, rag_service: RAGService | None = None, db_path=None) -> None:
        self.rag = rag_service or RAGService(db_path=db_path)
        self.db_path = db_path or getattr(self.rag, "db_path", None)

    def chat(self, project_id: str, message: str, top_k: int = 6) -> ChatReplyResponse:
        """Process user query, retrieve relevant evidence, and produce grounded response."""
        now = utc_now_iso()
        user_msg_id = f"msg_{uuid.uuid4().hex[:10]}"

        # Record user message
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO chat_history (id, project_id, role, message, sources_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_msg_id, project_id, "user", message.strip(), "[]", now),
            )

        # Retrieve grounded chunks
        chunks = self.rag.retrieve_context(project_id, message.strip(), top_k=top_k)

        sources: list[ChatSource] = [
            ChatSource(
                document_id=c.document_id,
                filename=c.filename,
                page_number=c.page_number,
                chunk_index=c.chunk_index,
                similarity_score=c.similarity_score,
                excerpt=c.text[:250] + ("..." if len(c.text) > 250 else ""),
            )
            for c in chunks
        ]

        if not chunks:
            reply_text = "Sufficient information was not found in the uploaded project documents to answer this question. Please upload relevant project artifacts."
            self._record_assistant_reply(project_id, reply_text, sources)
            return ChatReplyResponse(
                reply=reply_text,
                grounded=False,
                llm_configured=settings.is_gemini_configured(),
                sources=[],
            )

        api_key = settings.get_gemini_api_key()
        if not api_key:
            # Informative grounded extractive response without hallucination
            lines = [
                "**Grounded Intelligence Excerpts from Uploaded Project Documents:**\n",
            ]
            for i, c in enumerate(chunks[:4], start=1):
                page_info = f" (Page {c.page_number})" if c.page_number else ""
                lines.append(f"**[{i}] Source: {c.filename}{page_info}** [Score: {c.similarity_score:.2f}]\n> {c.text}\n")
            lines.append(
                "*(Note: Gemini API key is not configured in .env. Above are the exact verbatim excerpts retrieved by the RAG pipeline.)*"
            )
            reply_text = "\n".join(lines)
            self._record_assistant_reply(project_id, reply_text, sources)
            return ChatReplyResponse(
                reply=reply_text,
                grounded=True,
                llm_configured=False,
                sources=sources,
            )

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)

            context_lines = []
            for i, c in enumerate(chunks, start=1):
                page_info = f" (Page {c.page_number})" if c.page_number else ""
                label = f"{c.filename}{page_info}"
                context_lines.append(
                    f"--- Source Reference [{i}]: {label} ---\n"
                    f"{wrap_untrusted_document_text(label, c.text)}"
                )
            context_str = "\n\n".join(context_lines)

            # Retrieve recent conversation context for continuity
            history_rows = self.get_history(project_id, limit=6)
            history_text = "\n".join(f"{h.role.upper()}: {h.message}" for h in reversed(history_rows[:-1]))

            prompt = (
                f"RECENT CONVERSATION HISTORY:\n{history_text or 'None'}\n\n"
                f"GROUNDED PROJECT DOCUMENT EXCERPTS:\n{context_str}\n\n"
                f"TEAM QUESTION: {message}\n\n"
                "Please answer the question accurately using ONLY the document excerpts above. Cite each source with [Source: filename (Page X)]."
            )

            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=CHAT_SYSTEM_INSTRUCTION,
                    temperature=0.1,
                ),
            )
            reply_text = response.text or "Sufficient information was not found in the uploaded project documents."
            self._record_assistant_reply(project_id, reply_text, sources)
            return ChatReplyResponse(
                reply=reply_text,
                grounded=True,
                llm_configured=True,
                sources=sources,
            )

        except Exception as exc:
            logger.exception("Gemini call failed during conversational chat: %s", exc)
            fallback_text = (
                f"Gemini API invocation error: {exc}. "
                "Displaying retrieved grounded excerpts below instead:\n\n"
                + "\n\n".join(f"> **{c.filename}**: {c.text}" for c in chunks[:3])
            )
            self._record_assistant_reply(project_id, fallback_text, sources)
            return ChatReplyResponse(
                reply=fallback_text,
                grounded=True,
                llm_configured=True,
                sources=sources,
            )

    def _record_assistant_reply(self, project_id: str, message: str, sources: list[ChatSource]) -> None:
        asst_msg_id = f"msg_{uuid.uuid4().hex[:10]}"
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO chat_history (id, project_id, role, message, sources_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    asst_msg_id,
                    project_id,
                    "assistant",
                    message,
                    json.dumps([s.model_dump() for s in sources]),
                    now,
                ),
            )

    def get_history(self, project_id: str, limit: int = 50) -> list[ChatMessageResponse]:
        """Fetch chat history for a project ordered chronologically."""
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, role, message, sources_json, created_at
                FROM chat_history
                WHERE project_id = ?
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (project_id, limit),
            ).fetchall()

            history = []
            for r in rows:
                sources = []
                if r["sources_json"]:
                    try:
                        sources = [ChatSource(**s) for s in json.loads(r["sources_json"])]
                    except Exception:
                        sources = []
                history.append(
                    ChatMessageResponse(
                        id=r["id"],
                        project_id=r["project_id"],
                        role=r["role"],
                        message=r["message"],
                        sources=sources,
                        created_at=r["created_at"],
                    )
                )
            return history

    def clear_history(self, project_id: str) -> None:
        """Clear conversation history for a specific project."""
        with get_connection(self.db_path) as conn:
            conn.execute("DELETE FROM chat_history WHERE project_id = ?", (project_id,))
