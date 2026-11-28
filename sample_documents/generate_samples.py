"""Script to generate realistic test and sample documents across PDF, DOCX, CSV, and TXT."""

from pathlib import Path
import fitz  # PyMuPDF
from docx import Document

SAMPLE_DIR = Path(__file__).resolve().parent

def create_sample_files():
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Project Statement & SRS (PDF)
    pdf_path = SAMPLE_DIR / "Project_Charter_and_SRS.pdf"
    doc_pdf = fitz.open()

    page1 = doc_pdf.new_page()
    text_p1 = (
        "AI PROJECT INTELLIGENCE & RISK ADVISOR\n"
        "SYSTEM REQUIREMENTS SPECIFICATION & CHARTER\n\n"
        "1. PROJECT OBJECTIVE & OVERVIEW\n"
        "Software development teams and student project groups frequently struggle with incomplete planning, "
        "missed deadlines, undetected risks, and poor documentation. While teams generate project-related documents "
        "— proposals, meeting notes, sprint updates, task lists, and progress reports — extracting actionable intelligence "
        "from these scattered artifacts manually is time-consuming and often overlooked.\n\n"
        "The objective of this project is to develop an intelligent platform where teams upload their existing project "
        "documents and receive automated insights, risk forecasts, and actionable recommendations using a RAG architecture "
        "and a multi-agent pipeline.\n\n"
        "2. EXPECTED DELIVERABLES\n"
        "- Document ingestion pipeline accepting PDF, DOCX, CSV, and TXT artifacts.\n"
        "- RAG Knowledge Base with Sentence Transformers embeddings and persistent ChromaDB.\n"
        "- Multi-Agent Intelligence System (Scope Agent, Risk Agent, Blocker Agent, Documentation Agent).\n"
        "- Transparent Project Health Scoring engine.\n"
        "- Interactive SaaS Streamlit Dashboard and FastAPI backend."
    )
    page1.insert_text((50, 60), text_p1, fontsize=10)

    page2 = doc_pdf.new_page()
    text_p2 = (
        "3. PROJECT MILESTONES & SCHEDULE\n"
        "- Milestone 1: Document Ingestion and RAG Pipeline (Week 1-2 | Target Effort: 10 Hours)\n"
        "  Deliverables: Multi-format parsing, chunking, embedding generation, ChromaDB vector indexing, semantic search.\n"
        "- Milestone 2: Multi-Agent Intelligence System (Week 3-4 | Target Effort: 10 Hours)\n"
        "  Deliverables: Scope & Deliverable Agent, Risk Detection & Delivery Forecasting Agent, Blocker & Action Item Agent.\n"
        "- Milestone 3: Health Scoring, Chatbot & Production Dashboard (Week 5 | Target Effort: 8 Hours)\n\n"
        "4. TEAM RESPONSIBILITIES\n"
        "- Lead Engineer & Architect: Keshav (Architecture, RAG pipeline, agent prompts, FastAPI backend, UI design).\n"
        "- Quality Assurance & Testing: QA Specialist (Unit testing, validation test cases, edge cases).\n\n"
        "5. IDENTIFIED DEPENDENCIES & CONSTRAINTS\n"
        "- Dependency: Sentence-Transformers and ChromaDB vector store must be fully operational before Agent evaluation.\n"
        "- Technical Risk: External LLM rate limits or missing API keys could impact generative synthesis."
    )
    page2.insert_text((50, 60), text_p2, fontsize=10)
    doc_pdf.save(str(pdf_path))
    doc_pdf.close()
    print(f"Created: {pdf_path.name}")

    # 2. Meeting Notes & Sprint Updates (DOCX)
    docx_path = SAMPLE_DIR / "Sprint_Meeting_Notes.docx"
    doc_docx = Document()
    doc_docx.add_heading("Sprint Planning & Retrospective Meeting Notes", level=1)
    doc_docx.add_paragraph("Date: 2026-07-05 | Project: AI Project Intelligence & Risk Advisor")
    doc_docx.add_paragraph("Attendees: Keshav (Lead Developer), Scrum Master, Product Owner")

    doc_docx.add_heading("1. Sprint 1 Review & Impediments", level=2)
    doc_docx.add_paragraph(
        "Keshav reported: On Day 5, the team encountered frontend layout alignment issues. "
        "Action taken: Handled UI styling and migrated to structured layout templates."
    )
    doc_docx.add_paragraph(
        "On Day 15, in-depth code analysis inside the code editor section had issues where AI models were not "
        "returning detailed architectural insights. Action taken: The backend prompt was rewritten from basic prompt to "
        "structured few-shot prompting, successfully resolving the defect."
    )

    doc_docx.add_heading("2. Pending Decisions and Open Blockers", level=2)
    p_blockers = doc_docx.add_paragraph()
    p_blockers.add_run("- Blocker B-01: Final selection of LLM token rate limiter for high-volume batch processing is pending approval.\n")
    p_blockers.add_run("- Decision D-01: Pending decision on whether vector search should enforce strict cosine distance threshold of 0.35.\n")
    p_blockers.add_run("- Action Item A-01: Keshav to finalize automated test suite for Milestone 1 by end of week.\n")
    p_blockers.add_run("- Action Item A-02: Team to review risk scoring weights for critical dependencies (assignee unassigned, deadline not set).")

    # Table of sprint goals
    table = doc_docx.add_table(rows=1, cols=3)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = "Sprint #"
    hdr_cells[1].text = "Sprint Goal"
    hdr_cells[2].text = "Status"

    row1 = table.add_row().cells
    row1[0].text = "Sprint 1"
    row1[1].text = "Complete Document Ingestion and Vector Store integration"
    row1[2].text = "Completed"

    row2 = table.add_row().cells
    row2[0].text = "Sprint 2"
    row2[1].text = "Implement Multi-Agent Orchestrator and Risk Scoring"
    row2[2].text = "In Progress"

    doc_docx.save(str(docx_path))
    print(f"Created: {docx_path.name}")

    # 3. Sprint Backlog & Tasks (CSV)
    csv_backlog = SAMPLE_DIR / "Sprint_Tasks_Backlog.csv"
    csv_backlog.write_text(
        "US ID,Task ID,Task Description,Task Start Date,Task Completion Date,Team Member,Activity,Status,Original Estimate Effort (In Hours)\n"
        'US-01,T-01,"When user clicks on the Analyze Code button in the Code Editor, they should be able to get the complete insight of the code.",46204.0,46207.0,keshav,Unit Test,3- Completed,3.0\n'
        'US-01,T-02,"The Quick Analyze should be the fast and easy to dive into section, where it should be used for quick analysis of the code.",46209.0,46212.0,keshav,Unit Test,3- Completed,2.0\n'
        'US-02,T-03,"Build RAG retrieval pipeline with Sentence Transformers embeddings and ChromaDB.",46214.0,46218.0,keshav,Development,3- Completed,5.0\n'
        'US-03,T-04,"Implement Risk Detection and Delivery Forecasting Agent with structured Pydantic schema.",46220.0,,keshav,Development,In Progress,4.0\n'
        'US-04,T-05,"Design interactive Streamlit SaaS dashboard with Plotly visual cards.",46222.0,,keshav,UI Development,Pending,6.0\n',
        encoding="utf-8"
    )
    print(f"Created: {csv_backlog.name}")

    # 4. Defect Log (CSV)
    csv_defects = SAMPLE_DIR / "Defect_Log.csv"
    csv_defects.write_text(
        "Sl No,Submitted By,Submitted Date,Description,Detected Sprint,Assigned To,Type Of Defect,Action Taken,Action Taken Date,Status(Open/Closed),Remarks\n"
        '1,keshav,2026-07-03,"In the code editor section the detail insights were not being given by AI model.",Sprint 1,keshav,Standards,"In the backend the prompt section calling the model via API is changed from simple to detailed prompting.",2026-07-05,Closed,"Issue has been resolved and user is able to see in-detail insights."\n'
        '2,QA Lead,2026-07-06,"Scanned PDF files without text layer return empty extraction.",Sprint 2,keshav,Defect,"Added OCR-required status detection and clear user guidance.",2026-07-07,Closed,"Handled gracefully in PDFProcessor."\n'
        '3,Security Reviewer,2026-07-08,"Potential prompt injection from uploaded document headers.",Sprint 2,keshav,Security,"Implemented untrusted document text isolation delimiters.",2026-07-09,Closed,"Delimiters prevent prompt breakout."\n',
        encoding="utf-8"
    )
    print(f"Created: {csv_defects.name}")

    # 5. Project Impediments & Progress Notes (TXT)
    txt_notes = SAMPLE_DIR / "Project_Status_and_Impediments.txt"
    txt_notes.write_text(
        "PROJECT PROGRESS REPORT & DAILY STANDUP LOG\n"
        "Project: AI Project Intelligence & Risk Advisor\n\n"
        "Sprint 1 (Days 1 - 10):\n"
        "- Day 5: Impediment: Frontend layout alignment caused rendering overlaps in cards. Action taken: Rebuilt component styling with modern SaaS cards.\n"
        "- Day 8: Completed text extraction processors for PDF, DOCX, CSV, and plain text formats.\n"
        "- Day 10: ChromaDB vector store persistent collection established with cosine distance metric.\n\n"
        "Sprint 2 (Days 11 - 20):\n"
        "- Day 15: Impediment: AI model responses lacked depth when analyzing complex dependency graphs. Action taken: Upgraded system instructions to enforce strict evidence grounding and structured schema validation.\n"
        "- Day 17: Multi-agent orchestration pipeline initialized. Scope Agent and Risk Agent successfully separated into modular services.\n"
        "- Current Status: Milestone 1 complete. Milestone 2 agents ready for end-to-end integration.\n",
        encoding="utf-8"
    )
    print(f"Created: {txt_notes.name}")

if __name__ == "__main__":
    create_sample_files()
