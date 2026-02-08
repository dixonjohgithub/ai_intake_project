"""Route handler for intake configuration endpoints.

Provides the GET /api/configs endpoint that returns the catalog of available
product intake configurations for the frontend landing page.
"""

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.models.schemas import ConfigListResponse, ConfigSummary, StepSummary

router = APIRouter(tags=["configs"])

logger = logging.getLogger("app")


@router.get("/configs", response_model=ConfigListResponse)
async def list_configs(request: Request) -> ConfigListResponse:
    """Returns available product intake configurations.

    Retrieves all intake configs (enabled and disabled) from the config service
    and returns them in a format suitable for the frontend catalog page. Each
    config includes display metadata: product name, description, icon, question
    counts, and step summaries.

    Args:
        request: The incoming FastAPI request, used to access the config service
            stored on app.state.

    Returns:
        A ConfigListResponse containing a list of ConfigSummary entries.
    """
    try:
        config_service = request.app.state.config_service
        raw_configs = await config_service.list_configs()

        configs = [
            ConfigSummary(
                id=cfg["id"],
                product=cfg["product"],
                description=cfg.get("description", ""),
                icon=cfg.get("icon", "file-text"),
                enabled=cfg.get("enabled", True),
                platform_type=cfg.get("platform_type", "unknown"),
                question_count=cfg.get("question_count", 0),
                required_count=cfg.get("required_count", 0),
                optional_count=cfg.get("optional_count", 0),
                steps=[
                    StepSummary(id=s["id"], name=s["name"])
                    for s in cfg.get("steps", [])
                ],
            )
            for cfg in raw_configs
        ]

        return ConfigListResponse(configs=configs)

    except Exception as exc:
        logger.error(
            "",
            extra={
                "event_data": {
                    "event": "api.error",
                    "endpoint": "GET /api/configs",
                    "error": str(exc),
                }
            },
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Failed to load configurations."},
        )
