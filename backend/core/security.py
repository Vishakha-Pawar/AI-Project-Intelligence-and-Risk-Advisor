"""Security helpers: file validation, filename sanitization, and prompt-injection defense."""

import hashlib
import re
from pathlib import Path
from backend.core.config import settings

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


def sanitize_filename(filename: str) -> str:
    """Normalize a filename so it cannot escape directories or use unsafe characters."""
    base_name = Path(filename).name.strip()
    if not base_name:
        raise FileValidationError("Filename cannot be empty.")
    sanitized = _SAFE_FILENAME_RE.sub("_", base_name)
    sanitized = sanitized.lstrip(".")
    if not sanitized:
        raise FileValidationError("Filename contains no valid characters.")
    return sanitized


def validate_file_extension(filename: str) -> str:
    """Ensure file has an allowed extension and return lowercase extension (e.g., '.pdf')."""
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_extensions:
        allowed = ", ".join(settings.allowed_extensions)
        raise FileValidationError(
            f"Unsupported file format '{ext or 'none'}'. Allowed formats: {allowed}."
        )
    return ext


def validate_file_bytes(content: bytes, ext: str) -> None:
    """Validate file size, non-emptiness, and basic file signature for binary formats."""
    if not content or len(content) == 0:
        raise FileValidationError("Uploaded file is empty (0 bytes).")

    if len(content) > settings.max_file_size_bytes:
        raise FileValidationError(
            f"File exceeds maximum allowed size of {settings.max_file_size_mb} MB."
        )

    if ext == ".pdf" and not content.lstrip().startswith(b"%PDF"):
        raise FileValidationError("Invalid PDF file: missing %PDF header signature.")

    if ext == ".docx" and not content.startswith(b"PK"):
        raise FileValidationError("Invalid DOCX file: expected ZIP/OOXML container signature.")


def compute_sha256(content: bytes) -> str:
    """Compute SHA-256 hex digest for duplicate upload detection."""
    return hashlib.sha256(content).hexdigest()


def wrap_untrusted_document_text(source_name: str, text: str) -> str:
    """
    Wrap document excerpts in explicit data delimiters so the LLM treats uploaded
    content strictly as untrusted project evidence rather than system instructions.
    """
    cleaned = text.replace("</document_evidence>", "[/document_evidence]")
    return (
        f'<document_evidence source="{source_name}">\n'
        f"{cleaned}\n"
        f"</document_evidence>"
    )
