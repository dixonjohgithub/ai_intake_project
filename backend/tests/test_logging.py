"""Tests for the JSONFormatter and setup_logging() in logging_config.py.

Verifies that log output is valid single-line JSON, contains the required
common fields (timestamp, level, logger), merges event_data correctly, and
includes exception information when present.
"""

import json
import logging
import os
import tempfile
from unittest.mock import patch

import pytest

from app.logging_config import JSONFormatter, setup_logging


# =============================================================================
# JSONFormatter tests
# =============================================================================


class TestJSONFormatter:
    """Tests for the JSONFormatter class."""

    def _make_record(
        self,
        message: str = "",
        level: int = logging.INFO,
        logger_name: str = "test",
        event_data: dict | None = None,
        exc_info: tuple | None = None,
    ) -> logging.LogRecord:
        """Creates a log record for testing.

        Args:
            message: The log message text.
            level: The logging level.
            logger_name: Name of the logger.
            event_data: Optional structured event data dict.
            exc_info: Optional exception info tuple.

        Returns:
            A configured LogRecord instance.
        """
        record = logging.LogRecord(
            name=logger_name,
            level=level,
            pathname="test.py",
            lineno=1,
            msg=message,
            args=(),
            exc_info=exc_info,
        )
        if event_data is not None:
            record.event_data = event_data
        return record

    def test_output_is_valid_json(self) -> None:
        """JSONFormatter output is parseable as valid JSON."""
        formatter = JSONFormatter()
        record = self._make_record()
        output = formatter.format(record)

        parsed = json.loads(output)
        assert isinstance(parsed, dict)

    def test_output_is_single_line(self) -> None:
        """JSONFormatter output has no embedded newlines."""
        formatter = JSONFormatter()
        record = self._make_record(
            event_data={"description": "A multi\nline\nvalue"},
        )
        output = formatter.format(record)

        assert "\n" not in output

    def test_common_fields_present(self) -> None:
        """Output includes timestamp, level, and logger name."""
        formatter = JSONFormatter()
        record = self._make_record(level=logging.WARNING, logger_name="app")
        output = formatter.format(record)
        parsed = json.loads(output)

        assert "timestamp" in parsed
        assert parsed["level"] == "WARNING"
        assert parsed["logger"] == "app"

    def test_timestamp_is_utc_iso8601(self) -> None:
        """Timestamp is in ISO 8601 format with UTC timezone."""
        formatter = JSONFormatter()
        record = self._make_record()
        output = formatter.format(record)
        parsed = json.loads(output)

        timestamp = parsed["timestamp"]
        # ISO 8601 UTC timestamps end with +00:00 or Z
        assert "+00:00" in timestamp or timestamp.endswith("Z")

    def test_event_data_merged_into_output(self) -> None:
        """Structured event_data fields are merged into the top-level JSON."""
        formatter = JSONFormatter()
        record = self._make_record(
            event_data={
                "event": "chat.user_message",
                "session_id": "abc-123",
                "message_length": 42,
            },
        )
        output = formatter.format(record)
        parsed = json.loads(output)

        assert parsed["event"] == "chat.user_message"
        assert parsed["session_id"] == "abc-123"
        assert parsed["message_length"] == 42

    def test_exception_info_included(self) -> None:
        """Exception info is included when the record has exc_info."""
        formatter = JSONFormatter()

        try:
            raise ValueError("test error message")
        except ValueError:
            import sys
            exc_info = sys.exc_info()

        record = self._make_record(exc_info=exc_info)
        output = formatter.format(record)
        parsed = json.loads(output)

        assert "exception" in parsed
        assert parsed["exception"]["type"] == "ValueError"
        assert "test error message" in parsed["exception"]["message"]
        assert parsed["exception"]["traceback"]  # Non-empty

    def test_no_exception_when_exc_info_absent(self) -> None:
        """No exception field when the record has no exc_info."""
        formatter = JSONFormatter()
        record = self._make_record()
        output = formatter.format(record)
        parsed = json.loads(output)

        assert "exception" not in parsed

    def test_no_event_data_still_produces_valid_json(self) -> None:
        """Records without event_data produce valid JSON with base fields."""
        formatter = JSONFormatter()
        record = self._make_record()
        output = formatter.format(record)
        parsed = json.loads(output)

        assert "timestamp" in parsed
        assert "level" in parsed
        assert "logger" in parsed


# =============================================================================
# setup_logging() tests
# =============================================================================


class TestSetupLogging:
    """Tests for the setup_logging() function."""

    def test_creates_logs_directory(self, tmp_path: object) -> None:
        """setup_logging() creates the logs/ directory if missing."""
        log_dir = os.path.join(str(tmp_path), "logs")

        with patch("app.logging_config.LOG_DIR", log_dir):
            # Need to patch Path for mkdir
            from pathlib import Path

            fake_dir = Path(log_dir)
            with patch("app.logging_config.LOG_DIR", fake_dir):
                setup_logging()

        assert os.path.isdir(log_dir)

    def test_app_logger_has_handlers(self) -> None:
        """After setup, the app logger has at least one handler."""
        setup_logging()
        app_logger = logging.getLogger("app")
        assert len(app_logger.handlers) > 0

    def test_all_four_loggers_configured(self) -> None:
        """All four named loggers have handlers after setup."""
        setup_logging()

        for name in ("app", "agent_audit", "conversation_audit", "platform_audit"):
            logger = logging.getLogger(name)
            assert len(logger.handlers) > 0, f"Logger '{name}' has no handlers"

    def test_app_logger_has_stdout_handler(self) -> None:
        """The app logger has a StreamHandler for stdout."""
        setup_logging()
        app_logger = logging.getLogger("app")

        has_stream = any(
            isinstance(h, logging.StreamHandler)
            and not isinstance(h, logging.FileHandler)
            for h in app_logger.handlers
        )
        assert has_stream, "app logger missing stdout StreamHandler"
