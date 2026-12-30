"""
Duplicate incident detection endpoint.

GET /api/duplicates — Return all incidents flagged as possible duplicates,
                      grouped with their matched original.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.dependencies import OperatorUser
from app.database.connection import DbSession
from app.models.database import Incident
from app.schemas.incident import IncidentRead

router = APIRouter(tags=["duplicates"])


@router.get("/duplicates")
async def list_duplicates(
    db: DbSession,
    _user: OperatorUser,
) -> list[dict[str, Any]]:
    """
    Return every incident flagged as a possible duplicate, paired with its
    original.

    An incident is flagged when ``possible_duplicate_of`` is not NULL
    (set by the duplicate detection service after each call is processed).

    Response shape (array of objects)::

        [
          {
            "incident":        <IncidentRead>,   // the newer (flagged) incident
            "duplicate_of":    <IncidentRead>,   // the original incident
            "matched_fields":  ["location_text", "description"],
            "similarity_score": 0.82
          },
          ...
        ]

    - Neither incident is modified or deleted by this endpoint.
    - The ``similarity_score`` is reconstructed from the ``notes`` field of
      the ``duplicate_flagged`` action if present; otherwise null.
    """
    # Fetch all incidents with possible_duplicate_of set
    flagged_stmt = (
        select(Incident)
        .where(Incident.possible_duplicate_of.isnot(None))
        .options(selectinload(Incident.actions))
        .order_by(Incident.created_at.desc())
    )
    flagged_rows = (await db.execute(flagged_stmt)).scalars().all()

    if not flagged_rows:
        return []

    # Collect the original incident IDs
    original_ids: set[uuid.UUID] = {
        row.possible_duplicate_of for row in flagged_rows  # type: ignore[misc]
    }

    # Fetch originals in a single query
    originals_stmt = select(Incident).where(Incident.id.in_(original_ids))
    originals_map: dict[uuid.UUID, Incident] = {
        row.id: row
        for row in (await db.execute(originals_stmt)).scalars().all()
    }

    pairs: list[dict[str, Any]] = []
    for flagged in flagged_rows:
        original_id = flagged.possible_duplicate_of
        if original_id is None:
            continue
        original = originals_map.get(original_id)
        if original is None:
            continue

        # Try to extract similarity score from the action notes
        score: float | None = None
        matched_fields: list[str] = ["location_text", "description"]  # default
        for action in flagged.actions:
            if action.action_type == "duplicate_flagged" and action.notes:
                notes = action.notes
                # Notes format: "Possible duplicate of incident <id> (similarity score: 0.82)"
                try:
                    score_str = notes.split("similarity score:")[-1].strip().rstrip(")")
                    score = float(score_str)
                except (ValueError, IndexError):
                    pass

        pairs.append({
            "incident":        IncidentRead.model_validate(flagged),
            "duplicate_of":    IncidentRead.model_validate(original),
            "matched_fields":  matched_fields,
            "similarity_score": score,
        })

    return pairs
