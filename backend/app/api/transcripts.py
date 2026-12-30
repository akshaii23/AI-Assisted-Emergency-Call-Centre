"""
Transcript endpoints.

GET  /api/transcripts       — Paginated list of transcripts, optionally filtered by incident_id.
GET  /api/transcripts/{id}  — Single transcript by ID.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.core.dependencies import OperatorUser
from app.database.connection import DbSession
from app.models.database import Transcript
from app.schemas.transcript import TranscriptRead

router = APIRouter(tags=["transcripts"])


@router.get("/transcripts")
async def list_transcripts(
    db: DbSession,
    _user: OperatorUser,
    incident_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> dict[str, Any]:
    """
    Return a paginated list of transcripts sorted by ``created_at DESC``.

    Optional filter:
    - ``incident_id`` — restrict results to a single incident.

    Returns::

        {
            "items": [<TranscriptRead>, ...],
            "total": <int>,
            "page": <int>,
            "page_size": <int>,
        }
    """
    conditions = []
    if incident_id is not None:
        conditions.append(Transcript.incident_id == incident_id)

    # --- total count ---
    count_stmt = select(func.count()).select_from(Transcript)
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total: int = (await db.execute(count_stmt)).scalar_one()

    # --- paginated fetch ---
    offset = (page - 1) * page_size
    data_stmt = (
        select(Transcript)
        .order_by(Transcript.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    if conditions:
        data_stmt = data_stmt.where(*conditions)

    rows = (await db.execute(data_stmt)).scalars().all()
    items = [TranscriptRead.model_validate(row) for row in rows]

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/transcripts/{id}", response_model=TranscriptRead)
async def get_transcript(
    id: uuid.UUID,
    db: DbSession,
    _user: OperatorUser,
) -> TranscriptRead:
    """
    Return a single transcript by ID.

    Returns 404 if no transcript with the given ID exists.
    """
    stmt = select(Transcript).where(Transcript.id == id)
    row = (await db.execute(stmt)).scalar_one_or_none()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript {id} not found.",
        )

    return TranscriptRead.model_validate(row)
