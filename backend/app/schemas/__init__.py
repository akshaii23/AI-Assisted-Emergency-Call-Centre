"""
Pydantic schemas for CallDesk AI.

Re-exports every public schema so callers can do:

    from app.schemas import IncidentRead, AIAnalysisExtraction, ...
"""
from app.schemas.ai_analysis import AIAnalysisExtraction, AIAnalysisRead
from app.schemas.call_session import CallSessionCreate, CallSessionRead
from app.schemas.dashboard import DashboardSummary
from app.schemas.incident import IncidentFull, IncidentPatch, IncidentRead
from app.schemas.incident_action import IncidentActionCreate, IncidentActionRead
from app.schemas.transcript import TranscriptRead

__all__ = [
    # call session
    "CallSessionCreate",
    "CallSessionRead",
    # incident
    "IncidentRead",
    "IncidentFull",
    "IncidentPatch",
    # transcript
    "TranscriptRead",
    # AI analysis
    "AIAnalysisExtraction",
    "AIAnalysisRead",
    # incident action
    "IncidentActionCreate",
    "IncidentActionRead",
    # dashboard
    "DashboardSummary",
]
