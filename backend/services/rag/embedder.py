"""Local embedding generation service using Sentence Transformers."""

import os
# Force offline mode for cached models so imports and inference never hang on network pings
os.environ["HF_HUB_OFFLINE"] = "1"

from functools import lru_cache
from sentence_transformers import SentenceTransformer

from backend.core.config import settings
from backend.core.logging_config import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=2)
def _load_model(model_name: str) -> SentenceTransformer:
    """Load model with local cache priority to avoid remote network timeout checks."""
    logger.info("Loading SentenceTransformer embedding model: %s", model_name)
    try:
        # Fast path: load from local cache without checking remote HF Hub
        return SentenceTransformer(model_name, local_files_only=True)
    except Exception:
        # Fallback to standard load if not already in local cache
        return SentenceTransformer(model_name)


class EmbeddingService:
    """Generates normalized dense vector embeddings consistently for documents and queries."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.embedding_model

    @property
    def model(self) -> SentenceTransformer:
        return _load_model(self.model_name)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts into float vectors."""
        if not texts:
            return []
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """Embed a single query string using the same model and normalization."""
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Query text cannot be empty.")
        vector = self.model.encode(
            cleaned,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vector.tolist()
