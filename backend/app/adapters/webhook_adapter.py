"""Generic webhook submission adapter using httpx.

Submits intake payloads to any HTTP endpoint as a JSON POST request.
Supports custom headers for authentication or content negotiation.

Not registered in ADAPTER_REGISTRY for MVP1. Register when webhook
integration is needed by uncommenting the entry in registry.py.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx

from app.adapters.base import SubmissionAdapter, SubmissionResult

if TYPE_CHECKING:
    from app.audit_logger import AuditLogger


class WebhookAdapter(SubmissionAdapter):
    """Submits intake payloads to a generic HTTP webhook endpoint.

    Posts the aggregated payload as JSON to the configured URL with
    optional custom headers. Useful for internal APIs or services that
    don't have a dedicated adapter.
    """

    async def submit(
        self,
        payload: dict,
        platform_config: dict,
        audit: AuditLogger | None = None,
    ) -> SubmissionResult:
        """Posts the intake payload to the configured webhook URL.

        Args:
            payload: Aggregated intake responses as a JSON-serializable dict.
            platform_config: Webhook config with 'url', optional 'method'
                (defaults to "POST"), and optional 'headers' dict.

        Returns:
            SubmissionResult with success status. On success, the ticket_id
            is extracted from the response JSON's "id" or "ticket_id" field
            if present. The ticket_url is None (webhooks don't have a
            standard browse URL).
        """
        url = platform_config["url"]
        method = platform_config.get("method", "POST")
        headers = platform_config.get("headers", {})

        try:
            async with httpx.AsyncClient() as client:
                response = await client.request(
                    method=method,
                    url=url,
                    json=payload,
                    headers=headers,
                )
                response.raise_for_status()

            # Try to extract a ticket ID from the response if available
            response_data = response.json() if response.content else {}
            ticket_id = response_data.get("id") or response_data.get("ticket_id")

            return SubmissionResult(
                success=True,
                ticket_id=str(ticket_id) if ticket_id else None,
                ticket_url=None,
            )

        except Exception as exc:
            return SubmissionResult(
                success=False,
                ticket_id=None,
                ticket_url=None,
                error=f"Webhook submission failed: {exc}",
            )

    async def validate_connection(
        self,
        platform_config: dict,
        audit: AuditLogger | None = None,
    ) -> bool:
        """Always returns True — generic webhooks have no standard health check.

        Args:
            platform_config: Ignored for the webhook adapter.

        Returns:
            Always True. Webhook failures are caught at submit time.
        """
        return True
