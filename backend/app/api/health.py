"""
Health check endpoint.

GET /api/health — no authentication required.
Used for liveness probes and verifying the backend is running.
"""
from datetime import datetime, timezone

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict:
    """
    Returns the application status and current UTC timestamp.

    Response:
        {
            "status": "ok",
            "service": "CallDesk AI",
            "timestamp": "2024-01-15T10:30:00.000000Z"
        }
    """
    return {
        "status": "ok",
        "service": "CallDesk AI",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
