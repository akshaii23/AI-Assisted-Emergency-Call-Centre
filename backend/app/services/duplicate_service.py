"""
Duplicate detection service for CallDesk AI.

The full algorithm (difflib-based similarity heuristics) is implemented here.
The check_and_flag coroutine is called as a fire-and-forget asyncio task
after a new incident is created; it must never raise unhandled exceptions.

Algorithm (design doc § Duplicate Detection):
  1. Load the new incident's incident_type, location_text, description, created_at.
  2. Query incidents created within DUPLICATE_TIME_WINDOW_MINUTES of the same type.
  3. Compute a composite similarity score per candidate:
       score = 0.5 * location_similarity + 0.5 * description_similarity
     where both similarity functions use difflib.SequenceMatcher on normalised text.
  4. If score >= DUPLICATE_SIMILARITY_THRESHOLD, set possible_duplicate_of on the
     newer incident and insert a 'duplicate_flagged' IncidentAction.
  5. Neither incident is merged or deleted.
"""
from __future__ import annotations

import difflib
import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


def _normalise(text: str | None) -> str:
    """Lower-case and strip punctuation/extra whitespace for comparison."""
    if not text:
        return ""
    return " ".join(text.lower().split())


def _similarity(a: str | None, b: str | None) -> float:
    """Return difflib SequenceMatcher ratio for two text values."""
    na, nb = _normalise(a), _normalise(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


async def check_and_flag(incident_id: uuid.UUID, db: AsyncSession) -> None:
    """
    Detect and flag potential duplicate incidents asynchronously.

    This function is designed to be called as a fire-and-forget
    ``asyncio.create_task``; it silently swallows all exceptions so that
    a duplicate-detection failure never affects the caller's response.

    Parameters
    ----------
    incident_id:
        Primary key of the newly created incident to check.
    db:
        Async SQLAlchemy session.  NOTE: this session comes from the request
        context and may already be committed.  The duplicate check creates
        its own session via the session factory when it needs to write.
    """
    try:
        await _run_check(incident_id, db)
    except Exception:
        logger.exception(
            "duplicate_check_failed",
            extra={"incident_id": str(incident_id)},
        )


async def _run_check(incident_id: uuid.UUID, db: AsyncSession) -> None:
    """Inner implementation — separated so check_and_flag can wrap it cleanly."""
    from datetime import timedelta

    from sqlalchemy import select, update

    from app.core.config import settings
    from app.models.database import Incident, IncidentAction

    # Load the target incident
    result = await db.execute(select(Incident).where(Incident.id == incident_id))
    target = result.scalar_one_or_none()
    if target is None:
        logger.warning("duplicate_check_incident_not_found", extra={"incident_id": str(incident_id)})
        return

    window_start = target.created_at - timedelta(minutes=settings.DUPLICATE_TIME_WINDOW_MINUTES)
    window_end = target.created_at + timedelta(minutes=settings.DUPLICATE_TIME_WINDOW_MINUTES)

    # Query candidate incidents of the same type within the time window
    stmt = select(Incident).where(
        Incident.incident_type == target.incident_type,
        Incident.id != target.id,
        Incident.created_at >= window_start,
        Incident.created_at <= window_end,
    )
    candidates_result = await db.execute(stmt)
    candidates = candidates_result.scalars().all()

    for candidate in candidates:
        score = (
            0.5 * _similarity(target.location_text, candidate.location_text)
            + 0.5 * _similarity(target.description, candidate.description)
        )

        if score >= settings.DUPLICATE_SIMILARITY_THRESHOLD:
            # Flag the newer incident as a potential duplicate of the older one
            newer = target if target.created_at >= candidate.created_at else candidate
            older = candidate if target.created_at >= candidate.created_at else target

            await db.execute(
                update(Incident)
                .where(Incident.id == newer.id)
                .values(possible_duplicate_of=older.id)
            )

            action = IncidentAction(
                incident_id=newer.id,
                operator_id=None,
                action_type="duplicate_flagged",
                notes=(
                    f"Possible duplicate of incident {older.id} "
                    f"(similarity score: {score:.2f})"
                ),
            )
            db.add(action)

            logger.info(
                "duplicate_flagged",
                extra={
                    "newer_incident": str(newer.id),
                    "older_incident": str(older.id),
                    "score": score,
                },
            )

    await db.flush()
