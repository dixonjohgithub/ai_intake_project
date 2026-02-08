"""Test submission adapter for demos and development.

Used when external platform credentials (Jira, ServiceNow) are not
available. Instead of submitting to an external system, it generates
a fake ticket ID, builds a formatted summary of all responses, and
logs the result. This lets the full intake flow run end-to-end without
any external dependencies.

Set platform.type to "test" in the YAML config to use this adapter.
Switch to "jira" when real Jira credentials are available.
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from app.adapters.base import SubmissionAdapter, SubmissionResult

if TYPE_CHECKING:
    from app.audit_logger import AuditLogger

logger = logging.getLogger("app")


class TestAdapter(SubmissionAdapter):
    """Simulates platform submission for demos and development.

    Generates a fake ticket ID and logs the complete payload instead
    of calling an external API. Useful for testing the full intake flow
    without needing Jira credentials or network access.
    """

    async def submit(
        self,
        payload: dict,
        platform_config: dict,
        audit: AuditLogger | None = None,
    ) -> SubmissionResult:
        """Generates a fake ticket and logs the intake payload.

        Creates a ticket ID using "TEST-" prefix and a timestamp-based
        number. Logs the full payload so developers can verify the
        aggregated responses are correct.

        Args:
            payload: Aggregated intake responses mapped to platform field
                names (e.g., {"description": "...", "priority": "High"}).
            platform_config: Optional config dict. The test adapter does
                not require any specific fields, but accepts an optional
                "project_key" for the ticket ID prefix.

        Returns:
            SubmissionResult with success=True, a fake ticket ID, and
            a placeholder URL.
        """
        # Use a configurable prefix or default to "TEST"
        prefix = platform_config.get("project_key", "TEST")
        ticket_number = int(time.time()) % 100000
        ticket_id = f"{prefix}-{ticket_number}"

        logger.info(
            "",
            extra={
                "event_data": {
                    "event": "platform.submission",
                    "platform_type": "test",
                    "ticket_id": ticket_id,
                    "ticket_url": f"(test mode — no real ticket created)",
                    "payload_fields": list(payload.keys()),
                    "payload": payload,
                }
            },
        )

        return SubmissionResult(
            success=True,
            ticket_id=ticket_id,
            ticket_url=None,
        )

    async def validate_connection(
        self,
        platform_config: dict,
        audit: AuditLogger | None = None,
    ) -> bool:
        """Always returns True — the test adapter has no external dependencies.

        Args:
            platform_config: Ignored for the test adapter.

        Returns:
            Always True.
        """
        return True
