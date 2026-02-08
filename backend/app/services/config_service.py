"""Configuration service for loading and managing intake YAML configs.

Provides an abstract ConfigService interface and a FileConfigService
implementation that loads configs from the local filesystem. The config
service is used by route handlers to serve the intake catalog and to
load full configs for session creation.
"""

import logging
import os
from abc import ABC, abstractmethod

import yaml

from app.models.intake_config import IntakeConfig

logger = logging.getLogger("app")


class ConfigService(ABC):
    """Abstract base class for intake configuration services.

    All config service implementations must provide methods to list
    catalog entries and retrieve full configs by ID. This abstraction
    allows swapping between filesystem and database backends.
    """

    @abstractmethod
    async def list_configs(self) -> list[dict]:
        """Returns catalog entries for all available intake configs.

        Each entry contains display metadata for the frontend landing page:
        id, product name, description, icon, enabled status, question counts,
        and step summaries.

        Returns:
            A list of dicts, each representing one intake config summary.
        """
        ...

    @abstractmethod
    async def get_config(self, config_id: str) -> dict | None:
        """Returns the full intake config for the given config ID.

        Loads and returns the complete YAML config including questions,
        platform settings, and field aggregation rules. Used when creating
        a new session.

        Args:
            config_id: The unique identifier for the config (matches the
                YAML filename without extension).

        Returns:
            The full config dict if found, or None if no config matches
            the given ID.
        """
        ...


class FileConfigService(ConfigService):
    """Loads intake configs from YAML files on the local filesystem.

    Scans the configured directory for .yaml files, parses each one,
    and builds catalog entries. Invalid configs are logged and excluded
    from the catalog rather than crashing the application.

    Args:
        config_dir: Path to the directory containing YAML config files.
            Defaults to "app/configs" relative to the working directory.
    """

    def __init__(self, config_dir: str = "app/configs") -> None:
        """Initializes the file-based config service.

        Args:
            config_dir: Absolute or relative path to the directory
                containing intake YAML config files.
        """
        self.config_dir = config_dir

    async def list_configs(self) -> list[dict]:
        """Scans the config directory and returns catalog entries for all configs.

        Reads each .yaml file, extracts display metadata, and builds a list
        of config summaries. Files that fail to parse or validate are logged
        as errors and excluded from the results.

        Returns:
            A list of config summary dicts with keys: id, product,
            description, icon, enabled, platform_type, question_count,
            required_count, optional_count, steps.
        """
        configs: list[dict] = []

        if not os.path.isdir(self.config_dir):
            logger.warning(
                "",
                extra={
                    "event_data": {
                        "event": "app.config_error",
                        "error": f"Config directory not found: {self.config_dir}",
                    }
                },
            )
            return configs

        for filename in sorted(os.listdir(self.config_dir)):
            if not filename.endswith(".yaml") and not filename.endswith(".yml"):
                continue

            # Skip template and internal files (prefixed with underscore)
            if filename.startswith("_"):
                continue

            config_id = os.path.splitext(filename)[0]
            filepath = os.path.join(self.config_dir, filename)

            try:
                with open(filepath, "r") as file:
                    raw_config = yaml.safe_load(file)

                if not raw_config or not isinstance(raw_config, dict):
                    raise ValueError("YAML file is empty or not a dict")

                # Validate against the IntakeConfig Pydantic model to catch
                # schema errors at load time rather than during conversations
                validated = IntakeConfig(**raw_config)

                required_count = sum(
                    1 for q in validated.questions if q.required
                )
                optional_count = len(validated.questions) - required_count

                steps = []
                for step in validated.steps or []:
                    steps.append({
                        "id": step.id,
                        "name": step.name,
                    })

                config_summary = {
                    "id": config_id,
                    "product": validated.product,
                    "description": validated.description or "",
                    "icon": validated.icon or "file-text",
                    "enabled": validated.enabled,
                    "platform_type": validated.platform.type,
                    "question_count": len(validated.questions),
                    "required_count": required_count,
                    "optional_count": optional_count,
                    "steps": steps,
                }

                configs.append(config_summary)

            except Exception as exc:
                logger.error(
                    "",
                    extra={
                        "event_data": {
                            "event": "app.config_error",
                            "config_id": config_id,
                            "error": str(exc),
                        }
                    },
                )

        return configs

    async def get_config(self, config_id: str) -> dict | None:
        """Loads a full intake config by its ID from the filesystem.

        Looks for a YAML file matching the config_id in the config directory.
        Returns the complete parsed config dict or None if not found.

        Args:
            config_id: The config identifier (matches filename without extension).

        Returns:
            The full config dict if the file exists and parses successfully,
            or None if the file is not found or fails to parse.
        """
        # Try both .yaml and .yml extensions
        for extension in (".yaml", ".yml"):
            filepath = os.path.join(self.config_dir, f"{config_id}{extension}")
            if os.path.isfile(filepath):
                try:
                    with open(filepath, "r") as file:
                        raw_config = yaml.safe_load(file)

                    if raw_config and isinstance(raw_config, dict):
                        raw_config["id"] = config_id
                        return raw_config

                except Exception as exc:
                    logger.error(
                        "",
                        extra={
                            "event_data": {
                                "event": "app.config_error",
                                "config_id": config_id,
                                "error": f"Failed to load config: {exc}",
                            }
                        },
                    )
                    return None

        return None
