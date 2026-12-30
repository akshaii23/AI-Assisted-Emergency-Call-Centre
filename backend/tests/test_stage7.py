"""
Stage 7 unit tests — no live database required.

Covers:
  - Duplicate detection algorithm (similarity scoring + flagging logic)
  - Analytics service (zero-fill behaviour)
  - Dashboard summary schema
  - incidents filter: coordinates_verified param present
  - Rate limiter module imports cleanly
  - IncidentFull schema carries possible_duplicate field
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock


# ---------------------------------------------------------------------------
# Duplicate service — similarity helpers
# ---------------------------------------------------------------------------

class TestDuplicateSimilarity:
    """Test the _normalise and _similarity helpers directly."""

    def test_normalise_lowercases(self):
        from app.services.duplicate_service import _normalise
        assert _normalise("High Street") == "high street"

    def test_normalise_strips_extra_whitespace(self):
        from app.services.duplicate_service import _normalise
        assert _normalise("  a   b  ") == "a b"

    def test_normalise_none_returns_empty(self):
        from app.services.duplicate_service import _normalise
        assert _normalise(None) == ""

    def test_similarity_identical_strings(self):
        from app.services.duplicate_service import _similarity
        assert _similarity("fire on main street", "fire on main street") == 1.0

    def test_similarity_both_none(self):
        from app.services.duplicate_service import _similarity
        assert _similarity(None, None) == 1.0

    def test_similarity_one_none(self):
        from app.services.duplicate_service import _similarity
        assert _similarity("something", None) == 0.0

    def test_similarity_different_strings(self):
        from app.services.duplicate_service import _similarity
        score = _similarity("fire on main street", "road accident on bypass")
        assert 0.0 <= score < 0.5

    def test_similarity_very_similar_strings(self):
        from app.services.duplicate_service import _similarity
        score = _similarity(
            "car accident on high street near junction",
            "car accident on high street near the junction",
        )
        assert score >= 0.65

    def test_composite_score_above_threshold_for_duplicates(self):
        from app.services.duplicate_service import _similarity
        loc_sim = _similarity("12 High Street", "12 High Street")
        desc_sim = _similarity(
            "car crash injured driver",
            "car crash with injured driver",
        )
        score = 0.5 * loc_sim + 0.5 * desc_sim
        assert score >= 0.65

    def test_composite_score_below_threshold_for_different(self):
        from app.services.duplicate_service import _similarity
        loc_sim = _similarity("north side motorway", "south quay docks")
        desc_sim = _similarity("fire in warehouse", "medical emergency elderly person")
        score = 0.5 * loc_sim + 0.5 * desc_sim
        assert score < 0.65


# ---------------------------------------------------------------------------
# Analytics service — zero-fill (run via asyncio.run, no plugin needed)
# ---------------------------------------------------------------------------

class TestAnalyticsZeroFill:

    def _make_db(self, rows):
        """Return a mock async session whose execute() returns *rows*."""
        db = MagicMock()
        db.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=rows)))
        return db

    def test_by_category_zero_fills_all_types(self):
        from app.services.analytics_service import by_category, _INCIDENT_TYPES

        mock_row = MagicMock()
        mock_row.incident_type = "fire"
        mock_row.count = 3
        db = self._make_db([mock_row])

        result = asyncio.run(by_category(db))
        returned_types = {r["incident_type"] for r in result}

        assert returned_types == set(_INCIDENT_TYPES)
        fire_entry = next(r for r in result if r["incident_type"] == "fire")
        assert fire_entry["count"] == 3
        road_entry = next(r for r in result if r["incident_type"] == "road_accident")
        assert road_entry["count"] == 0

    def test_by_priority_zero_fills_all(self):
        from app.services.analytics_service import by_priority, _PRIORITY_SUGGESTIONS

        db = self._make_db([])
        result = asyncio.run(by_priority(db))
        returned_priorities = {r["priority_suggestion"] for r in result}
        assert returned_priorities == set(_PRIORITY_SUGGESTIONS)
        assert all(r["count"] == 0 for r in result)

    def test_by_status_zero_fills_all(self):
        from app.services.analytics_service import by_status, _STATUSES

        db = self._make_db([])
        result = asyncio.run(by_status(db))
        returned_statuses = {r["status"] for r in result}
        assert returned_statuses == set(_STATUSES)
        assert all(r["count"] == 0 for r in result)


# ---------------------------------------------------------------------------
# Dashboard schema
# ---------------------------------------------------------------------------

class TestDashboardSummarySchema:
    def test_schema_accepts_valid_data(self):
        from app.schemas.dashboard import DashboardSummary

        data = DashboardSummary(
            total_incidents=10,
            new_incidents=3,
            critical_review_count=1,
            urgent_review_count=2,
            resolved_incidents=4,
            needs_human_review_count=2,
            incident_queue=[],
        )
        assert data.total_incidents == 10
        assert data.incident_queue == []

    def test_schema_defaults_incident_queue_to_empty(self):
        from app.schemas.dashboard import DashboardSummary

        data = DashboardSummary(
            total_incidents=0,
            new_incidents=0,
            critical_review_count=0,
            urgent_review_count=0,
            resolved_incidents=0,
            needs_human_review_count=0,
        )
        assert data.incident_queue == []


# ---------------------------------------------------------------------------
# IncidentFull — possible_duplicate field
# ---------------------------------------------------------------------------

class TestIncidentFullSchema:
    def test_possible_duplicate_field_defaults_to_none(self):
        from app.schemas.incident import IncidentFull

        data = dict(
            id=uuid.uuid4(),
            call_session_id=None,
            caller_name=None,
            caller_phone=None,
            incident_type="fire",
            location_text=None,
            latitude=None,
            longitude=None,
            coordinates_verified=False,
            description=None,
            people_involved=None,
            priority_suggestion="routine_review",
            status="new",
            needs_human_review=False,
            assigned_to=None,
            possible_duplicate_of=None,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        full = IncidentFull(**data)
        assert full.possible_duplicate is None

    def test_possible_duplicate_summary_schema(self):
        from app.schemas.incident import PossibleDuplicateSummary

        summary = PossibleDuplicateSummary(
            id=uuid.uuid4(),
            incident_type="fire",
            location_text="High Street",
            created_at=datetime.now(timezone.utc),
        )
        assert summary.incident_type == "fire"


# ---------------------------------------------------------------------------
# Rate limiter module
# ---------------------------------------------------------------------------

class TestRateLimiter:
    def test_limiter_importable(self):
        from app.core.rate_limit import limiter
        assert limiter is not None

    def test_limiter_is_slowapi_limiter(self):
        from app.core.rate_limit import limiter
        from slowapi import Limiter
        assert isinstance(limiter, Limiter)


# ---------------------------------------------------------------------------
# incidents filter — coordinates_verified param
# Inspect the source file directly to avoid importing the jose-dependent chain
# ---------------------------------------------------------------------------

class TestIncidentsFilterCoordinatesVerified:

    def test_coordinates_verified_in_incidents_source(self):
        """
        Verify the coordinates_verified filter is present in the incidents
        endpoint source without importing the full module (which needs jose).
        """
        import pathlib
        source = pathlib.Path(
            "app/api/incidents.py"
        ).read_text(encoding="utf-8")
        assert "coordinates_verified" in source, (
            "coordinates_verified filter not found in app/api/incidents.py"
        )

    def test_coordinates_verified_condition_applied(self):
        """The condition must actually be used to filter, not just declared."""
        import pathlib
        source = pathlib.Path(
            "app/api/incidents.py"
        ).read_text(encoding="utf-8")
        assert "Incident.coordinates_verified" in source, (
            "Incident.coordinates_verified filter condition not found"
        )

