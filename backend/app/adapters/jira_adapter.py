"""Jira submission adapter using the atlassian-python-api library.

Submits intake payloads as Jira issues via the REST API. Credentials
are read from environment variables (JIRA_USER_EMAIL, JIRA_API_TOKEN),
not from the YAML config — secrets never live in config files.

This is the primary platform adapter for MVP1. The adapter is registered
in the adapter registry and used when a YAML config has platform.type: "jira".
"""

import logging
import os

from atlassian import Jira

from app.adapters.base import SubmissionAdapter, SubmissionResult

logger = logging.getLogger("app")


class JiraAdapter(SubmissionAdapter):
    """Submits intake payloads as Jira issues.

    Creates issues using the Jira REST API via atlassian-python-api.
    The project key, issue type, and base URL come from the YAML config.
    Authentication credentials come from environment variables.
    """

    def _get_client(self, platform_config: dict) -> Jira:
        """Creates an authenticated Jira client.

        Credentials are sourced from environment variables to keep them
        out of YAML config files and version control.

        Args:
            platform_config: Platform config dict containing 'base_url'.

        Returns:
            An authenticated Jira client instance.
        """
        return Jira(
            url=platform_config["base_url"],
            username=os.environ["JIRA_USER_EMAIL"],
            password=os.environ["JIRA_API_TOKEN"],
        )

    async def submit(
        self, payload: dict, platform_config: dict
    ) -> SubmissionResult:
        """Creates a Jira issue with the aggregated intake payload.

        Builds the issue fields from the platform config (project key,
        issue type) and the payload (all mapped question responses).
        Returns the created issue's key and browse URL.

        Args:
            payload: Aggregated intake responses mapped to Jira field
                names (e.g., {"description": "...", "priority": {"name": "High"}}).
            platform_config: Jira config with 'project_key', 'issue_type',
                and 'base_url'.

        Returns:
            SubmissionResult with success=True and the issue key/URL on
            success, or success=False with an error message on failure.
        """
        try:
            jira = self._get_client(platform_config)

            issue = jira.issue_create(
                fields={
                    "project": {"key": platform_config["project_key"]},
                    "issuetype": {"name": platform_config["issue_type"]},
                    **payload,
                }
            )

            ticket_id = issue["key"]
            ticket_url = f"{platform_config['base_url']}/browse/{ticket_id}"

            return SubmissionResult(
                success=True,
                ticket_id=ticket_id,
                ticket_url=ticket_url,
            )

        except Exception as exc:
            return SubmissionResult(
                success=False,
                ticket_id=None,
                ticket_url=None,
                error=f"Jira submission failed: {exc}",
            )

    async def validate_connection(
        self, platform_config: dict
    ) -> bool:
        """Checks that Jira credentials are valid by calling the myself() endpoint.

        Args:
            platform_config: Jira config with 'base_url'.

        Returns:
            True if the credentials are valid and Jira is reachable,
            False otherwise.
        """
        try:
            jira = self._get_client(platform_config)
            jira.myself()
            return True
        except Exception:
            return False
