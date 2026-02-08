"""Structured JSON logging configuration for the Agentic Intake System.

Sets up four log streams (application, agent audit, conversation audit,
platform audit) with JSON formatting and rotating file handlers. All logs
use JSONL format (one JSON object per line) for machine-parseable output.

Call setup_logging() once at application startup before emitting any logs.
"""

import json
import logging
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).parent.parent / "logs"

# 50 MB per log file, keep 10 rotated backups
MAX_BYTES = 50 * 1024 * 1024
BACKUP_COUNT = 10


class JSONFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects.

    Produces JSONL output with a UTC timestamp, log level, logger name, and
    any extra event_data fields merged into the top-level object. Exception
    info is included as a nested "exception" object when present.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Formats a log record as a single-line JSON string.

        Args:
            record: The log record to format.

        Returns:
            A JSON string representing the log entry, with no trailing newline.
        """
        log_entry: dict = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
        }

        # Merge structured event data from the log call's extra dict
        if hasattr(record, "event_data"):
            log_entry.update(record.event_data)

        # Include exception info if present
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info),
            }

        return json.dumps(log_entry, default=str, ensure_ascii=False)


def setup_logging() -> None:
    """Configures the four structured log streams for the application.

    Creates rotating file handlers for each log stream and attaches the
    JSONFormatter. Also adds a stdout handler on the app logger for
    development visibility.

    Log streams:
        - app (logs/app.log): General application events, startup, errors.
        - agent_audit (logs/agent_audit.log): LLM calls, agent decisions.
        - conversation_audit (logs/conversation_audit.log): User/assistant messages.
        - platform_audit (logs/platform_audit.log): External API calls.

    Returns:
        None.
    """
    LOG_DIR.mkdir(exist_ok=True)

    json_formatter = JSONFormatter()

    log_streams = [
        ("app", "app.log", logging.DEBUG),
        ("agent_audit", "agent_audit.log", logging.DEBUG),
        ("conversation_audit", "conversation_audit.log", logging.INFO),
        ("platform_audit", "platform_audit.log", logging.INFO),
    ]

    for logger_name, filename, level in log_streams:
        stream_logger = logging.getLogger(logger_name)
        stream_logger.setLevel(level)

        # Skip adding handlers if they already exist (avoids duplicates on reload)
        if not stream_logger.handlers:
            file_handler = RotatingFileHandler(
                LOG_DIR / filename,
                maxBytes=MAX_BYTES,
                backupCount=BACKUP_COUNT,
            )
            file_handler.setFormatter(json_formatter)
            stream_logger.addHandler(file_handler)

    # Also log app events to stdout for development visibility
    app_logger = logging.getLogger("app")
    has_stdout_handler = any(
        isinstance(h, logging.StreamHandler) and h.stream == sys.stdout
        for h in app_logger.handlers
    )
    if not has_stdout_handler:
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setFormatter(json_formatter)
        stdout_handler.setLevel(logging.INFO)
        app_logger.addHandler(stdout_handler)
