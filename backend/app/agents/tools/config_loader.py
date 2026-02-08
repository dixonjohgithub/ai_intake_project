"""YAML configuration file loader with Pydantic validation.

Loads intake YAML config files from disk, parses them, and validates
them against the IntakeConfig Pydantic model. Invalid configs get clear
error messages pointing to exactly what's wrong, so intake owners can
fix their YAML without needing developer help.

This module is used by the config service at startup to load all available
configs, and by agents at runtime to load a specific config for a session.
"""

import logging
import os

import yaml
from pydantic import ValidationError

from app.models.intake_config import IntakeConfig

logger = logging.getLogger("app")


def load_config(file_path: str) -> IntakeConfig:
    """Reads a YAML file and validates it against the IntakeConfig schema.

    Parses the YAML content and runs it through Pydantic validation,
    catching schema errors (missing fields, wrong types, invalid
    combinations) with clear error messages.

    Args:
        file_path: Absolute or relative path to a .yaml config file.

    Returns:
        A validated IntakeConfig model instance.

    Raises:
        FileNotFoundError: If the file does not exist at the given path.
        ValueError: If the YAML is empty, not a dict, or fails Pydantic
            validation. The error message includes specific field-level
            details from the validation failure.
    """
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Config file not found: {file_path}")

    with open(file_path, "r") as file:
        raw_config = yaml.safe_load(file)

    if not raw_config or not isinstance(raw_config, dict):
        raise ValueError(
            f"Config file is empty or not a valid YAML dict: {file_path}"
        )

    try:
        config = IntakeConfig(**raw_config)
    except ValidationError as exc:
        # Re-raise as ValueError with readable error details so callers
        # don't need to import Pydantic to handle config errors
        raise ValueError(
            f"Config validation failed for '{file_path}':\n{exc}"
        ) from exc

    return config


def load_all_configs(config_dir: str) -> list[IntakeConfig]:
    """Scans a directory and loads all valid YAML config files.

    Iterates over all .yaml and .yml files in the directory, validates
    each one, and returns the list of successfully loaded configs. Files
    that fail validation are logged as errors but do not prevent other
    configs from loading — one bad config shouldn't take down the whole
    catalog.

    Args:
        config_dir: Path to the directory containing YAML config files.

    Returns:
        A list of validated IntakeConfig instances for all files that
        loaded successfully. May be empty if the directory doesn't exist
        or all files are invalid.
    """
    configs: list[IntakeConfig] = []

    if not os.path.isdir(config_dir):
        logger.warning(
            "",
            extra={
                "event_data": {
                    "event": "app.config_error",
                    "error": f"Config directory not found: {config_dir}",
                }
            },
        )
        return configs

    for filename in sorted(os.listdir(config_dir)):
        if not filename.endswith(".yaml") and not filename.endswith(".yml"):
            continue

        # Skip template and internal files (prefixed with underscore)
        if filename.startswith("_"):
            continue

        file_path = os.path.join(config_dir, filename)

        try:
            config = load_config(file_path)
            configs.append(config)

            logger.info(
                "",
                extra={
                    "event_data": {
                        "event": "app.config_loaded",
                        "config_id": os.path.splitext(filename)[0],
                        "product": config.product,
                        "enabled": config.enabled,
                        "question_count": len(config.questions),
                        "platform_type": config.platform.type,
                        "validation_result": "valid",
                    }
                },
            )

        except (ValueError, FileNotFoundError) as exc:
            # Log the error but keep loading other configs — one broken
            # config shouldn't prevent the rest from being available
            logger.error(
                "",
                extra={
                    "event_data": {
                        "event": "app.config_error",
                        "config_id": os.path.splitext(filename)[0],
                        "error": str(exc),
                    }
                },
            )

    return configs
