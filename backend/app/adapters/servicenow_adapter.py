"""ServiceNow submission adapter using httpx.

Submits intake payloads as ServiceNow requests via the REST Table API.
Credentials are read from environment variables (SNOW_USERNAME, SNOW_PASSWORD).

Not registered in ADAPTER_REGISTRY for MVP1. Register when ServiceNow
integration is needed by uncommenting the entry in registry.py.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import httpx

from app.adapters.base import SubmissionAdapter, SubmissionResult

if TYPE_CHECKING:
    from app.audit_logger import AuditLogger


class ServiceNowAdapter(SubmissionAdapter):
    """Submits intake payloads as ServiceNow requests.

    Creates records in a ServiceNow table via the REST API. The instance
    domain, table name, and optional category/assignment_group come from
    the YAML config. Authentication uses basic auth with credentials
    from environment variables.
    """

    async def submit(
        self,
        payload: dict,
        platform_config: dict,
        audit: AuditLogger | None = None,
    ) -> SubmissionResult:
        """Creates a ServiceNow record with the aggregated intake payload.

        Posts to the ServiceNow Table API with the category, assignment
        group, and all mapped question responses.

        Args:
            payload: Aggregated intake responses mapped to ServiceNow
                field names.
            platform_config: ServiceNow config with 'instance' and 'table',
                plus optional 'category' and 'assignment_group'.

        Returns:
            SubmissionResult with success status and ticket details.
        """
        instance = platform_config["instance"]
        table = platform_config["table"]
        url = f"https://{instance}/api/now/table/{table}"

        request_body = {
            **payload,
        }
        if platform_config.get("category"):
            request_body["category"] = platform_config["category"]
        if platform_config.get("assignment_group"):
            request_body["assignment_group"] = platform_config["assignment_group"]

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=request_body,
                    auth=(
                        os.environ["SNOW_USERNAME"],
                        os.environ["SNOW_PASSWORD"],
                    ),
                    headers={"Accept": "application/json"},
                )
                response.raise_for_status()

            result = response.json()["result"]
            ticket_number = result["number"]
            sys_id = result["sys_id"]
            ticket_url = (
                f"https://{instance}/nav_to.do?"
                f"uri=sc_request.do?sys_id={sys_id}"
            )

            return SubmissionResult(
                success=True,
                ticket_id=ticket_number,
                ticket_url=ticket_url,
            )

        except Exception as exc:
            return SubmissionResult(
                success=False,
                ticket_id=None,
                ticket_url=None,
                error=f"ServiceNow submission failed: {exc}",
            )

    async def validate_connection(
        self,
        platform_config: dict,
        audit: AuditLogger | None = None,
    ) -> bool:
        """Tests ServiceNow connectivity with a minimal API call.

        Args:
            platform_config: ServiceNow config with 'instance'.

        Returns:
            True if credentials are valid and the instance is reachable,
            False otherwise.
        """
        try:
            instance = platform_config["instance"]
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://{instance}/api/now/table/sys_user?sysparm_limit=1",
                    auth=(
                        os.environ["SNOW_USERNAME"],
                        os.environ["SNOW_PASSWORD"],
                    ),
                )
                return response.status_code == 200
        except Exception:
            return False
