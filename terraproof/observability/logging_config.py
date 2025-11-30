"""
TerraProof Logging Configuration

Structured logging configuration for the TerraProof forensic system.

Features:
    - Configurable log levels (DEBUG, INFO, WARNING, ERROR)
    - File and console handlers
    - JSON structured logging for production
    - Forensic case context logging

Usage:
    >>> from terraproof.observability import setup_logging, get_logger
    >>> setup_logging(level="DEBUG", log_file="terraproof.log")
    >>> logger = get_logger("my_module")
    >>> logger.info("Processing case", extra={"case_id": "CASE-001"})
"""

import os
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


# ─────────────────────────────────────────────────────────────────────────────
# Configuration Constants
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Environment variables
ENV_LOG_LEVEL = "TERRAPROOF_LOG_LEVEL"
ENV_LOG_FILE = "TERRAPROOF_LOG_FILE"
ENV_LOG_FORMAT = "TERRAPROOF_LOG_FORMAT"

# Log directory
LOG_DIR = Path(__file__).parent.parent.parent / "logs"


# ─────────────────────────────────────────────────────────────────────────────
# Custom Formatters
# ─────────────────────────────────────────────────────────────────────────────

class JSONFormatter(logging.Formatter):
    """
    JSON formatter for structured logging in production.

    Outputs logs as JSON objects for easy parsing by log aggregation systems.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add extra fields
        if hasattr(record, "case_id"):
            log_data["case_id"] = record.case_id
        if hasattr(record, "agent_name"):
            log_data["agent_name"] = record.agent_name
        if hasattr(record, "tool_name"):
            log_data["tool_name"] = record.tool_name
        if hasattr(record, "duration"):
            log_data["duration_ms"] = record.duration

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)


class ForensicFormatter(logging.Formatter):
    """
    Custom formatter for forensic logging with case context.

    Adds visual indicators and structured output for forensic cases.
    """

    LEVEL_ICONS = {
        "DEBUG": "🔍",
        "INFO": "ℹ️",
        "WARNING": "⚠️",
        "ERROR": "❌",
        "CRITICAL": "🚨",
    }

    def format(self, record: logging.LogRecord) -> str:
        # Get level icon
        icon = self.LEVEL_ICONS.get(record.levelname, "•")

        # Build base message
        timestamp = datetime.now().strftime(DEFAULT_DATE_FORMAT)
        base = f"{timestamp} {icon} [{record.levelname}] {record.name}"

        # Add context
        context_parts = []
        if hasattr(record, "case_id"):
            context_parts.append(f"case={record.case_id}")
        if hasattr(record, "agent_name"):
            context_parts.append(f"agent={record.agent_name}")
        if hasattr(record, "tool_name"):
            context_parts.append(f"tool={record.tool_name}")

        if context_parts:
            base += f" ({', '.join(context_parts)})"

        # Add message
        message = f"{base}: {record.getMessage()}"

        # Add duration if present
        if hasattr(record, "duration"):
            message += f" [{record.duration:.2f}ms]"

        # Add exception if present
        if record.exc_info:
            message += f"\n{self.formatException(record.exc_info)}"

        return message


# ─────────────────────────────────────────────────────────────────────────────
# Logging Setup Functions
# ─────────────────────────────────────────────────────────────────────────────

def setup_logging(
    level: Optional[str] = None,
    log_file: Optional[str] = None,
    console: bool = True,
    json_format: bool = False,
    forensic_format: bool = True
) -> None:
    """
    Configure logging for TerraProof.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (creates directory if needed)
        console: Whether to output to console
        json_format: Use JSON structured logging (for production)
        forensic_format: Use forensic formatter with icons

    Example:
        >>> setup_logging(level="DEBUG", log_file="terraproof.log")
        >>> setup_logging(json_format=True)  # For production
    """
    # Determine log level
    if level is None:
        level = os.getenv(ENV_LOG_LEVEL, DEFAULT_LOG_LEVEL)
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Remove existing handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Set root logger level
    root_logger.setLevel(log_level)

    # Select formatter
    if json_format:
        formatter = JSONFormatter()
    elif forensic_format:
        formatter = ForensicFormatter()
    else:
        formatter = logging.Formatter(DEFAULT_LOG_FORMAT, DEFAULT_DATE_FORMAT)

    # Add console handler
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # Add file handler
    if log_file:
        log_path = Path(log_file)
        if not log_path.is_absolute():
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            log_path = LOG_DIR / log_file

        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_path)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Log configuration
    logging.info(f"Logging configured: level={level}, file={log_file}, json={json_format}")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a module.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured logger instance

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("Processing started")
    """
    return logging.getLogger(name)


def cleanup_logs(*log_files: str) -> int:
    """
    Remove old log files.

    Args:
        *log_files: Log file paths to remove

    Returns:
        Number of files removed
    """
    removed = 0
    for log_file in log_files:
        path = Path(log_file)
        if not path.is_absolute():
            path = LOG_DIR / log_file

        if path.exists():
            path.unlink()
            removed += 1

    return removed


# ─────────────────────────────────────────────────────────────────────────────
# Context Logging Helpers
# ─────────────────────────────────────────────────────────────────────────────

class CaseLogAdapter(logging.LoggerAdapter):
    """
    Logger adapter that adds case context to all log messages.

    Usage:
        >>> logger = get_logger(__name__)
        >>> case_logger = CaseLogAdapter(logger, case_id="CASE-001")
        >>> case_logger.info("Processing started")
    """

    def __init__(self, logger: logging.Logger, case_id: str, **extra):
        super().__init__(logger, {"case_id": case_id, **extra})

    def process(self, msg: str, kwargs: dict) -> tuple:
        # Add case context to extra
        extra = kwargs.get("extra", {})
        extra.update(self.extra)
        kwargs["extra"] = extra
        return msg, kwargs


def get_case_logger(name: str, case_id: str, **extra) -> CaseLogAdapter:
    """
    Get a logger with case context attached.

    Args:
        name: Logger name
        case_id: Case identifier
        **extra: Additional context fields

    Returns:
        Logger adapter with case context

    Example:
        >>> logger = get_case_logger(__name__, "CASE-PLT-2024-001")
        >>> logger.info("OCR extraction complete")
    """
    base_logger = get_logger(name)
    return CaseLogAdapter(base_logger, case_id, **extra)


# ─────────────────────────────────────────────────────────────────────────────
# Log Summary Utilities
# ─────────────────────────────────────────────────────────────────────────────

def print_log_summary(log_file: str, max_lines: int = 50) -> dict[str, Any]:
    """
    Display summary of log file contents.

    Args:
        log_file: Path to log file
        max_lines: Maximum lines to display

    Returns:
        Dictionary with log statistics
    """
    path = Path(log_file)
    if not path.is_absolute():
        path = LOG_DIR / log_file

    if not path.exists():
        return {"error": f"Log file not found: {path}"}

    with open(path) as f:
        lines = f.readlines()

    stats = {
        "total_lines": len(lines),
        "debug_count": sum(1 for l in lines if "DEBUG" in l),
        "info_count": sum(1 for l in lines if "INFO" in l),
        "warning_count": sum(1 for l in lines if "WARNING" in l),
        "error_count": sum(1 for l in lines if "ERROR" in l),
        "critical_count": sum(1 for l in lines if "CRITICAL" in l),
    }

    print(f"\n{'=' * 60}")
    print(f"Log Summary: {path.name}")
    print(f"{'=' * 60}")
    print(f"Total entries: {stats['total_lines']}")
    print(f"  DEBUG:    {stats['debug_count']}")
    print(f"  INFO:     {stats['info_count']}")
    print(f"  WARNING:  {stats['warning_count']}")
    print(f"  ERROR:    {stats['error_count']}")
    print(f"  CRITICAL: {stats['critical_count']}")

    if lines:
        print(f"\n--- Last {min(max_lines, len(lines))} entries ---\n")
        for line in lines[-max_lines:]:
            print(line.rstrip())

    print(f"{'=' * 60}\n")

    return stats
