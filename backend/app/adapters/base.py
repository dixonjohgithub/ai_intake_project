"""Base interface for platform submission adapters.

All ticketing platform integrations (Jira, ServiceNow, webhook, test)
implement the SubmissionAdapter abstract class. This decouples agent
logic from platform specifics — agents call a generic submit, and the
adapter handles the platform-specific API calls.

Adding a new platform means creating one adapter file and registering
it in the registry. No agent code changes needed.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class SubmissionResult:
    """Result of a platform submission attempt.

    Returned by every adapter's submit() method. Callers check the
    success flag and either use the ticket details or handle the error.

    Attributes:
        success: Whether the submission completed successfully.
        ticket_id: Platform-specific ticket identifier (e.g., "ALPHA-123").
            None if submission failed.
        ticket_url: Direct URL to the created ticket on the platform.
            None if submission failed.
        error: Human-readable error message explaining what went wrong.
            None if submission succeeded.
    """

    success: bool
    ticket_id: str | None
    ticket_url: str | None
    error: str | None = field(default=None)


class SubmissionAdapter(ABC):
    """Abstract base class that all platform adapters implement.

    Each platform (Jira, ServiceNow, webhook, test) provides its own
    implementation of submit() and validate_connection(). The adapter
    registry maps platform type strings to adapter classes, so the
    submission tool can dispatch to the correct one without knowing
    platform details.
    """

    @abstractmethod
    async def submit(
        self, payload: dict, platform_config: dict
    ) -> SubmissionResult:
        """Submits the aggregated intake payload to the platform.

        Takes the field-mapped payload (built by the aggregation tool)
        and the platform-specific config from the YAML file, then creates
        a ticket/record on the target platform.

        Args:
            payload: Aggregated intake responses mapped to platform field
                names (e.g., {"description": "...", "priority": "High"}).
            platform_config: Platform connection settings from the YAML
                config's platform.config section (e.g., project_key,
                base_url for Jira).

        Returns:
            A SubmissionResult with success status, ticket details on
            success, or error message on failure.
        """
        ...

    @abstractmethod
    async def validate_connection(
        self, platform_config: dict
    ) -> bool:
        """Checks that credentials and config are valid for this platform.

        Used at startup or before submission to verify the adapter can
        reach the platform. Should not create or modify any data.

        Args:
            platform_config: Platform connection settings from the YAML
                config's platform.config section.

        Returns:
            True if the connection is valid and the adapter can submit,
            False if credentials are invalid or the platform is unreachable.
        """
        ...
