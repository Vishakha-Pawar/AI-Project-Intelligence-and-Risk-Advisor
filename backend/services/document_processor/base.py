"""Abstract base class for format-specific document text extractors."""

from abc import ABC, abstractmethod
from pathlib import Path
from backend.models.entities import ExtractionResult


class BaseDocumentProcessor(ABC):
    """Interface that every document format processor must implement."""

    @abstractmethod
    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract structured text and page metadata from a file on disk."""
        raise NotImplementedError
