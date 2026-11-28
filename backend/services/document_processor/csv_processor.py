"""CSV text extraction processor using Pandas."""

from pathlib import Path
import pandas as pd

from backend.core.logging_config import get_logger
from backend.models.entities import ExtractedPage, ExtractionResult
from backend.services.document_processor.base import BaseDocumentProcessor

logger = get_logger(__name__)


class CSVProcessor(BaseDocumentProcessor):
    """Reads CSV tables with Pandas and formats non-empty rows into meaningful text."""

    def extract(self, file_path: Path) -> ExtractionResult:
        df = None
        last_error: Exception | None = None
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                df = pd.read_csv(file_path, encoding=encoding, dtype=str, keep_default_na=False)
                break
            except Exception as exc:
                last_error = exc

        if df is None:
            logger.warning("Failed to parse CSV %s: %s", file_path.name, last_error)
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message=f"Could not parse CSV file: {last_error}",
            )

        # Clean column names and drop completely empty rows/columns
        df.columns = [str(c).strip() if str(c).strip() else f"Column_{i+1}" for i, c in enumerate(df.columns)]
        df = df.dropna(how="all")

        lines: list[str] = [f"CSV Columns: {', '.join(df.columns)}"]
        valid_rows = 0
        for idx, row in df.iterrows():
            pairs = []
            for col in df.columns:
                val = str(row[col]).strip()
                if val:
                    pairs.append(f"{col}: {val}")
            if pairs:
                valid_rows += 1
                lines.append(f"Row {valid_rows}: " + " | ".join(pairs))

        if valid_rows == 0:
            return ExtractionResult(
                content="",
                pages=[],
                page_count=0,
                status="failed",
                error_message="CSV file contains no non-empty data rows.",
            )

        combined = "\n".join(lines).strip()
        return ExtractionResult(
            content=combined,
            pages=[
                ExtractedPage(
                    page_number=1,
                    text=combined,
                    metadata={"row_count": valid_rows, "column_count": len(df.columns)},
                )
            ],
            page_count=1,
            status="extracted",
            metadata={
                "row_count": valid_rows,
                "column_count": len(df.columns),
                "columns": list(df.columns),
            },
        )
