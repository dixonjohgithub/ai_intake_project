"""Platform submission tool for the intake agent pipeline.

Orchestrates the final submission step: aggregates answers into a
platform payload, dispatches to the correct adapter via the registry,
and stores the result in session state.

This is the last step in the submission pipeline. It reads the platform
type from the config, uses the adapter registry to get the right adapter,
and calls submit(). The adapter pattern means this tool doesn't know
anything about Jira, ServiceNow, or any specific platform — it just
dispatches.
"""

from app.adapters.registry import get_adapter
from app.agents.tools.aggregation_tool import aggregate_fields
from app.audit_logger import current_audit_logger


async def submit_intake(state: dict) -> dict:
    """Aggregates answers and submits to the configured platform.

    Builds the submission payload from session answers using the
    aggregation tool, then dispatches to the correct platform adapter
    via the adapter registry. Updates session state with the ticket
    details on success.

    Reads the current request's AuditLogger from the context variable
    and passes it to the adapter for platform audit logging. The
    context variable is set by the FastAPI endpoint before processing.

    Args:
        state: The ADK session state dict containing "config" (with
            platform type and config) and "answers" (all validated
            responses). Mutated in place to store ticket_id and
            ticket_url on success.

    Returns:
        On success: {"status": "submitted", "ticket_id": "...", "ticket_url": "..."}
        On failure: {"status": "error", "error": "..."}
    """
    config = state["config"]
    platform_type = config["platform"]["type"]
    platform_config = config["platform"]["config"]

    payload = aggregate_fields(state)

    # Read the audit logger from the request-scoped context variable
    # so platform adapters can log API calls without changing tool signatures
    audit = current_audit_logger.get(None)

    adapter = get_adapter(platform_type)
    result = await adapter.submit(payload, platform_config, audit=audit)

    if result.success:
        state["ticket_id"] = result.ticket_id
        state["ticket_url"] = result.ticket_url

        return {
            "status": "submitted",
            "ticket_id": result.ticket_id,
            "ticket_url": result.ticket_url,
        }
    else:
        return {
            "status": "error",
            "error": result.error,
        }
