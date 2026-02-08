"""Adapter registry for platform submission dispatch.

Maps platform type strings (from YAML configs) to adapter classes.
The submission tool calls get_adapter() with the platform type and
gets back an instantiated adapter ready to submit.

To add a new platform:
1. Create the adapter file implementing SubmissionAdapter
2. Import it here
3. Add it to ADAPTER_REGISTRY
"""

from app.adapters.base import SubmissionAdapter
from app.adapters.jira_adapter import JiraAdapter
from app.adapters.test_adapter import TestAdapter
# Uncomment these when the platform integrations are needed:
# from app.adapters.servicenow_adapter import ServiceNowAdapter
# from app.adapters.webhook_adapter import WebhookAdapter


# Maps platform type strings (from YAML config platform.type) to adapter classes.
# Only registered adapters can be used for submission.
ADAPTER_REGISTRY: dict[str, type[SubmissionAdapter]] = {
    "jira": JiraAdapter,
    "test": TestAdapter,
    # "servicenow": ServiceNowAdapter,  # Register when ServiceNow access is available
    # "webhook": WebhookAdapter,        # Register when webhook integration is needed
}


def get_adapter(platform_type: str) -> SubmissionAdapter:
    """Looks up and instantiates the adapter for the given platform type.

    Called by the submission tool to dispatch to the correct platform.
    The platform type comes from the YAML config's platform.type field.

    Args:
        platform_type: Platform identifier string (e.g., "jira", "test").
            Must match a key in ADAPTER_REGISTRY.

    Returns:
        An instantiated SubmissionAdapter ready to call submit() on.

    Raises:
        ValueError: If the platform type is not registered, with a message
            listing all supported platforms.
    """
    adapter_cls = ADAPTER_REGISTRY.get(platform_type)

    if not adapter_cls:
        supported = list(ADAPTER_REGISTRY.keys())
        raise ValueError(
            f"Unknown platform '{platform_type}'. "
            f"Supported platforms: {supported}"
        )

    return adapter_cls()
