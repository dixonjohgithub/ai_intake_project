"""Route handler for intake configuration endpoints.

Provides the GET /api/configs endpoint that returns the catalog of available
product intake configurations for the frontend landing page.
"""

from fastapi import APIRouter

router = APIRouter(tags=["configs"])


@router.get("/configs")
async def list_configs() -> dict:
    """Returns available product intake configurations.

    Retrieves all intake configs (enabled and disabled) from the config service
    and returns them in a format suitable for the frontend catalog page.

    Returns:
        A dict with a "configs" key containing a list of config summaries.
    """
    # TODO(Task 3.0): Implement full config listing from config service
    return {"configs": []}
