"""
CallDesk AI — FastAPI application entry point.

IMPORTANT: This is an academic prototype only.
It must never connect to real emergency dispatch services.
Human operators must review all AI suggestions before any action is taken.
"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.rate_limit import limiter

from app.core.exceptions import (
    AppException,
    AudioValidationError,
    DatabaseError,
    JSONParseError,
    OllamaUnavailableError,
    PiperUnavailableError,
    UnauthorisedError,
    WhisperUnavailableError,
)
from app.utils.logging_config import configure_logging, get_logger

# ---------------------------------------------------------------------------
# Bootstrap logging before anything else
# ---------------------------------------------------------------------------
configure_logging()
logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown hooks
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.core.config import settings
    from app.database.connection import init_db
    from app.database.supabase_client import init_supabase

    logger.info(
        "calldesk_ai_starting",
        message="CallDesk AI backend starting — academic prototype only",
        warning="Never connect to real emergency dispatch services",
    )

    # Initialise database engine and Supabase client
    init_db(settings.DATABASE_URL)
    init_supabase(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)

    yield

    logger.info("calldesk_ai_stopping", message="Shutting down gracefully")


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
def create_app() -> FastAPI:
    # Import settings lazily so tests can override env vars before import
    from app.core.config import settings

    # -------------------------------------------------------------------
    # Rate limiter — shared across the application
    # Uses client IP address as the rate-limit key.
    # -------------------------------------------------------------------

    application = FastAPI(
        title="CallDesk AI",
        description=(
            "AI-Assisted Emergency Call Centre Management System — "
            "Academic prototype. For demonstration only. "
            "Never connects to real emergency services."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # -----------------------------------------------------------------------
    # Rate limiter state — stored on app.state so slowapi can find it
    # -----------------------------------------------------------------------
    application.state.limiter = limiter
    application.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # -----------------------------------------------------------------------
    # CORS
    # -----------------------------------------------------------------------
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.FRONTEND_ORIGIN],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    # -----------------------------------------------------------------------
    # Request-ID middleware
    # Injects a unique request_id into every structlog context so all log
    # lines for a single request share the same ID.
    # -----------------------------------------------------------------------
    @application.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            path=request.url.path,
            method=request.method,
        )
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # -----------------------------------------------------------------------
    # Exception handlers
    # -----------------------------------------------------------------------
    @application.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        """
        Map typed application exceptions to HTTP responses.
        Internal detail is logged server-side only — never sent to the client.
        """
        status_map: dict[type[AppException], int] = {
            AudioValidationError:    400,
            UnauthorisedError:       403,
            WhisperUnavailableError: 503,
            OllamaUnavailableError:  503,
            DatabaseError:           503,
            # Soft failures — return 200 so the caller interface can proceed
            PiperUnavailableError:   200,
            JSONParseError:          200,
        }
        status_code = status_map.get(type(exc), 500)
        log = get_logger(__name__)
        if status_code >= 500:
            log.error(
                "app_exception",
                exc_type=type(exc).__name__,
                message=exc.message,
                detail=exc.detail,
                status_code=status_code,
            )
        else:
            log.warning(
                "app_exception",
                exc_type=type(exc).__name__,
                message=exc.message,
                status_code=status_code,
            )
        return JSONResponse(
            status_code=status_code,
            content={
                "error": type(exc).__name__,
                "message": exc.message,
            },
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        log = get_logger(__name__)
        log.error(
            "unhandled_exception",
            exc_type=type(exc).__name__,
            message=str(exc),
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "InternalServerError",
                "message": "An unexpected error occurred.",
            },
        )

    # -----------------------------------------------------------------------
    # Routers
    # Register all API routers under the /api prefix.
    # Routers with only stub implementations are registered but return 501
    # until their respective tasks are completed in later stages.
    # -----------------------------------------------------------------------
    from app.api.health import router as health_router
    application.include_router(health_router, prefix="/api")

    # Stub routers — implemented in Stages 3–7
    # Importing them here means they appear in Swagger UI immediately
    # and return a clear error if called before implementation.
    from app.api import (
        actions,
        admin,
        analytics,
        calls,
        dashboard,
        duplicates,
        incidents,
        transcripts,
    )

    # Each stub module will have its router registered once implemented.
    # For now, register them only if they define a `router` attribute.
    for module_name, module in [
        ("calls", calls),
        ("incidents", incidents),
        ("actions", actions),
        ("dashboard", dashboard),
        ("analytics", analytics),
        ("duplicates", duplicates),
        ("transcripts", transcripts),
        ("admin", admin),
    ]:
        if hasattr(module, "router"):
            application.include_router(module.router, prefix="/api")

    return application


app = create_app()
