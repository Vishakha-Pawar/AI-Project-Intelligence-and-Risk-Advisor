"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Resolve workspace root directory (two levels up from backend/core/config.py)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)


def _resolve_path(env_var: str, default_rel: str) -> Path:
    raw = os.getenv(env_var, default_rel)
    path = Path(raw)
    if not path.is_absolute():
        path = (BASE_DIR / path).resolve()
    return path


@dataclass(frozen=True)
class Settings:
    """Central configuration settings for the application."""

    app_name: str = "AI Project Intelligence & Risk Advisor"
    app_env: str = os.getenv("APP_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # Server
    backend_host: str = os.getenv("BACKEND_HOST", "127.0.0.1")
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    backend_url: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

    # Storage paths
    database_path: Path = _resolve_path("DATABASE_PATH", "storage/project_intelligence.db")
    chroma_persist_dir: Path = _resolve_path("CHROMA_PERSIST_DIR", "storage/chroma")
    upload_dir: Path = _resolve_path("UPLOAD_DIR", "storage/uploads")
    log_file_path: Path = BASE_DIR / "storage" / "app.log"

    # File upload limits
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "25"))
    allowed_extensions: tuple[str, ...] = (".pdf", ".docx", ".csv", ".txt")

    # RAG Pipeline
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "800"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "150"))
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "6"))

    # Gemini AI
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    def get_gemini_api_key(self) -> str | None:
        """Return Gemini API key from environment without caching secrets in logs."""
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key or key.strip() in ("", "your_gemini_api_key_here"):
            return None
        return key.strip()

    def is_gemini_configured(self) -> bool:
        return self.get_gemini_api_key() is not None

    def ensure_directories(self) -> None:
        """Create required runtime storage directories."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.log_file_path.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
