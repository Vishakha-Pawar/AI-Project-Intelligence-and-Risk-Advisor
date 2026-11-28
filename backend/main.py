"""FastAPI backend application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import agents, documents, insights, projects, rag
from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.database.db import init_db

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Perform application startup tasks."""
    logger.info("Initializing SQLite database tables and indexes...")
    init_db()
    settings.ensure_directories()
    logger.info("Application startup complete. Ready to serve requests.")
    yield
    logger.info("Application shutting down...")


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Intelligent multi-format document ingestion, semantic chunking, and persistent RAG vector retrieval system.",
    lifespan=lifespan,
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(rag.router)
app.include_router(agents.router)
app.include_router(insights.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "app_name": settings.app_name,
        "milestone": "Milestone 1 - Document Ingestion & RAG Pipeline",
        "status": "online",
        "docs_url": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "database": "sqlite_ready",
        "vector_store": "chromadb_ready",
        "embedding_model": settings.embedding_model,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.backend_host, port=settings.backend_port, reload=True)
