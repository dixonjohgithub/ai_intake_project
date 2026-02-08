"""Centralized model configuration for all intake agents.

Provides a single function that returns the correct model value for
LlmAgent constructors. Supports two modes controlled by environment
variables:

    1. Direct mode (default) — returns the model name as a plain string.
       Used outside the corporate network with standard Gemini API access.

    2. Corporate mode — wraps the model name in a ModelADKClient instance.
       Used inside the corporate network where model access goes through
       a managed proxy.

Environment variables:
    GEMINI_MODEL: The model name to use (default: "gemini-2.0-flash").
    USE_CORPORATE_CLIENT: Set to "true" to enable corporate ModelADKClient
        wrapping. Any other value (or unset) uses direct mode.

Usage:
    from app.agents.model_config import get_model

    agent = LlmAgent(
        name="my_agent",
        model=get_model(),
        ...
    )
"""

import os


def get_model():
    """Returns the model value for LlmAgent constructors.

    Reads the model name from the GEMINI_MODEL environment variable
    (defaulting to "gemini-2.0-flash") and optionally wraps it in a
    ModelADKClient for corporate network access.

    Returns:
        A plain string model name in direct mode, or a ModelADKClient
        instance in corporate mode. Both are valid values for the
        LlmAgent ``model`` parameter.
    """
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    use_corporate = os.getenv("USE_CORPORATE_CLIENT", "false").lower() == "true"

    if use_corporate:
        # Import inside the branch so the corporate SDK is only required
        # when USE_CORPORATE_CLIENT=true — avoids import errors in
        # environments where the SDK is not installed
        from model_adk_client import ModelADKClient

        return ModelADKClient(model_name=model_name)

    return model_name
