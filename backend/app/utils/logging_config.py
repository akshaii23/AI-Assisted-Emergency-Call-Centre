"""
Structlog configuration for CallDesk AI.

Configures structlog to output structured JSON logs with:
  - UTC timestamps in ISO-8601 format
  - Log level
  - Logger name
  - Request ID (injected per-request by middleware)
  - Exception tracebacks when present

Usage:
    from app.utils.logging_config import configure_logging, get_logger

    # Call once at application startup (in main.py)
    configure_logging()

    # In any module
    logger = get_logger(__name__)
    logger.info("incident_created", incident_id=str(incident_id), status="new")
"""
from __future__ import annotations

import logging
import sys

import structlog


def configure_logging(log_level: str = "INFO") -> None:
    """
    Configure structlog with JSON rendering and stdlib integration.
    Call this once at application startup before the first log statement.
    """
    # Set the root stdlib logger level so that libraries that use logging
    # (e.g. uvicorn, sqlalchemy) are also captured at the right level.
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper(), logging.INFO),
    )

    shared_processors: list[structlog.types.Processor] = [
        # Add log level as a string field
        structlog.stdlib.add_log_level,
        # Add UTC ISO timestamp
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        # Format exception info into the event dict
        structlog.processors.format_exc_info,
        # Render stack info
        structlog.processors.StackInfoRenderer(),
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            # Merge in context variables bound with structlog.contextvars.bind_contextvars
            structlog.contextvars.merge_contextvars,
            # Final renderer — JSON for production, colourful console for dev
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper(), logging.INFO)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a structlog logger bound to the given module name."""
    return structlog.get_logger(name).bind(logger=name)
