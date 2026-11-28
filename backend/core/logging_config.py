"""Centralized logging configuration with secret redaction."""

import logging
import re
from backend.core.config import settings

_SECRET_PATTERN = re.compile(r"(AIza[0-9A-Za-z\-_]{20,}|GEMINI_API_KEY=[^\s]+)")


class SecretRedactingFilter(logging.Filter):
    """Prevents accidental API key leakage in application logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _SECRET_PATTERN.sub("[REDACTED_KEY]", record.msg)
        if record.args:
            redacted_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    redacted_args.append(_SECRET_PATTERN.sub("[REDACTED_KEY]", arg))
                else:
                    redacted_args.append(arg)
            record.args = tuple(redacted_args)
        return True


def setup_logging() -> logging.Logger:
    """Configure root logger for console and file output."""
    settings.ensure_directories()
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    if not root_logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.addFilter(SecretRedactingFilter())
        root_logger.addHandler(console_handler)

        file_handler = logging.FileHandler(settings.log_file_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.addFilter(SecretRedactingFilter())
        root_logger.addHandler(file_handler)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(name)
