"""FastAPI entry point for the Agentic Intake System backend.

Initializes the FastAPI application, configures CORS for the frontend dev server,
loads environment variables, registers API route modules, and sets up structured
logging on startup. This is the single entry point for the backend — all HTTP
requests flow through here to the appropriate route handler.

Run locally with:
    uvicorn app.main:app --reload --port 8000
"""

import logging
import os
import re
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from google.adk import Runner
from google.adk.sessions import InMemorySessionService

from app.agents.orchestrator import build_orchestrator
from app.logging_config import setup_logging
from app.routes import chat, config, sessions
from app.services.audit_logger import AuditLogger
from app.services.config_service import FileConfigService

# Load environment variables from .env before anything else accesses them
load_dotenv()

logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    """Manages application startup and shutdown lifecycle events.

    On startup: initializes structured logging, loads intake configs from the
    filesystem, and logs a startup summary. On shutdown: placeholder for future
    cleanup (e.g., closing database connections).

    Args:
        application: The FastAPI application instance.

    Yields:
        None — control returns to FastAPI to serve requests.
    """
    setup_logging()

    # MongoDB config storage is planned for production but not yet implemented.
    # For now, always use the filesystem-based config service.
    mongo_uri = os.environ.get("MONGO_URI")
    if mongo_uri:
        logger.info(
            "",
            extra={
                "event_data": {
                    "event": "app.startup",
                    "message": "MONGO_URI is set but MongoDB config support is not yet "
                    "implemented. Using filesystem config service for now.",
                }
            },
        )

    config_dir = os.path.join(os.path.dirname(__file__), "configs")
    config_service = FileConfigService(config_dir=config_dir)
    application.state.config_service = config_service

    # ADK session service for storing conversation state in memory.
    # Will be replaced with a persistent store for production.
    session_service = InMemorySessionService()
    application.state.session_service = session_service

    # Lookup map from session_id → user_id so the status endpoint can retrieve
    # sessions without requiring the user_id in the URL path
    application.state.session_lookup: dict[str, str] = {}

    # Build the agent hierarchy once at startup — the tree is stateless
    # (uses contextvars for request-scoped data) so it can be shared
    # across all concurrent requests safely
    root_agent = build_orchestrator()
    application.state.agent = root_agent

    # Create the ADK Runner once at startup. app_name must match the
    # value used when creating sessions in sessions.py ("intake_system")
    runner = Runner(
        app_name="intake_system",
        agent=root_agent,
        session_service=session_service,
    )
    application.state.runner = runner

    # Load configs and log startup summary
    loaded_configs = await config_service.list_configs()
    enabled_count = sum(1 for c in loaded_configs if c.get("enabled", True))

    logger.info(
        "",
        extra={
            "event_data": {
                "event": "app.startup",
                "config_source": "filesystem",
                "configs_loaded": len(loaded_configs),
                "configs_enabled": enabled_count,
                "adapters_registered": ["jira"],
                "environment": "development",
                "log_dir": "logs/",
            }
        },
    )

    for cfg in loaded_configs:
        logger.info(
            "",
            extra={
                "event_data": {
                    "event": "app.config_loaded",
                    "config_id": cfg.get("id", "unknown"),
                    "product": cfg.get("product", "unknown"),
                    "enabled": cfg.get("enabled", True),
                    "question_count": cfg.get("question_count", 0),
                    "platform_type": cfg.get("platform_type", "unknown"),
                    "validation_result": "valid",
                }
            },
        )

    yield

    # Shutdown — future cleanup goes here


app = FastAPI(
    title="Agentic Intake System API",
    description="Backend API for the agentic conversational intake system.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware — allow the frontend dev server to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# HTTP request/response logging middleware
# ---------------------------------------------------------------------------

# Matches session_id in URL paths like /api/chat/{session_id} or
# /api/sessions/{session_id}/status
_SESSION_ID_PATTERN = re.compile(r"/api/(?:chat|sessions)/([^/]+)")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Logs structured events for every HTTP request and response.

    Emits an ``app.request`` event when a request arrives and an
    ``app.response`` event when the response is sent, including latency
    measured via ``AuditLogger.timed()``. Extracts session_id from the URL
    path when available for log correlation.
    """

    async def dispatch(self, request: Request, call_next: object) -> Response:
        """Processes a request through the middleware chain with logging.

        Args:
            request: The incoming HTTP request.
            call_next: The next middleware or route handler in the chain.

        Returns:
            The HTTP response from the downstream handler.
        """
        method = request.method
        path = request.url.path

        # Extract session_id from the URL path if present
        session_id_match = _SESSION_ID_PATTERN.search(path)
        session_id = session_id_match.group(1) if session_id_match else None

        logger.info(
            "",
            extra={
                "event_data": {
                    "event": "app.request",
                    "method": method,
                    "path": path,
                    "session_id": session_id,
                }
            },
        )

        with AuditLogger.timed("http_request") as timing:
            response = await call_next(request)

        logger.info(
            "",
            extra={
                "event_data": {
                    "event": "app.response",
                    "method": method,
                    "path": path,
                    "status_code": response.status_code,
                    "latency_ms": round(timing["latency_ms"], 2),
                    "session_id": session_id,
                }
            },
        )

        return response


# Add request logging middleware — runs after CORS so it only sees
# requests that pass CORS checks
app.add_middleware(RequestLoggingMiddleware)

# Register route modules under the /api prefix
app.include_router(config.router, prefix="/api")
app.include_router(sessions.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Returns a simple health check response.

    Used to verify the backend is running and reachable. No authentication
    required. Useful for load balancers and development smoke tests.

    Returns:
        A dict with status "ok".
    """
    return {"status": "ok"}
