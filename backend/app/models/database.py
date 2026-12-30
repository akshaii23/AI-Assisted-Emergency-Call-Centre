"""
SQLAlchemy ORM models for CallDesk AI.

All six models mirror the PostgreSQL tables created in the SQL migrations.
Column types, constraints, and relationships match the migration files exactly.

Models:
    Profile         → public.profiles
    CallSession     → public.call_sessions
    Incident        → public.incidents
    Transcript      → public.transcripts
    AIAnalysis      → public.ai_analyses
    IncidentAction  → public.incident_actions
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
class Profile(Base):
    __tablename__ = "profiles"

    id:         Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    full_name:  Mapped[str | None] = mapped_column(Text, nullable=True)
    email:      Mapped[str]        = mapped_column(String(255), unique=True, nullable=False)
    role:       Mapped[str]        = mapped_column(
        String(20), nullable=False, default="operator",
        # operator | administrator
    )
    created_at: Mapped[datetime]   = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    assigned_incidents: Mapped[list["Incident"]] = relationship(
        "Incident", back_populates="assignee", foreign_keys="Incident.assigned_to"
    )
    actions: Mapped[list["IncidentAction"]] = relationship(
        "IncidentAction", back_populates="operator"
    )

    __table_args__ = (
        CheckConstraint("role IN ('operator', 'administrator')", name="ck_profiles_role"),
    )

    def __repr__(self) -> str:
        return f"<Profile id={self.id} email={self.email!r} role={self.role!r}>"


# ---------------------------------------------------------------------------
# CallSession
# ---------------------------------------------------------------------------
class CallSession(Base):
    __tablename__ = "call_sessions"

    id:                Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    started_at:        Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    ended_at:          Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    audio_path:        Mapped[str | None]      = mapped_column(Text, nullable=True)
    consent:           Mapped[bool]            = mapped_column(Boolean, nullable=False, default=False)
    processing_status: Mapped[str]             = mapped_column(
        String(20), nullable=False, default="pending"
    )
    language:          Mapped[str | None]      = mapped_column(String(10), nullable=True)

    # Relationship
    incident: Mapped["Incident | None"] = relationship(
        "Incident", back_populates="call_session", uselist=False
    )

    __table_args__ = (
        CheckConstraint(
            "processing_status IN ('pending','transcribing','analysing','completed','failed','partial','pending_ai')",
            name="ck_call_sessions_status"
        ),
    )

    def __repr__(self) -> str:
        return f"<CallSession id={self.id} status={self.processing_status!r}>"


# ---------------------------------------------------------------------------
# Incident
# ---------------------------------------------------------------------------
class Incident(Base):
    __tablename__ = "incidents"

    id:                   Mapped[uuid.UUID]  = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    call_session_id:      Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("call_sessions.id", ondelete="SET NULL"), nullable=True
    )
    caller_name:          Mapped[str | None]  = mapped_column(Text, nullable=True)
    caller_phone:         Mapped[str | None]  = mapped_column(Text, nullable=True)
    incident_type:        Mapped[str | None]  = mapped_column(String(30), nullable=True)
    location_text:        Mapped[str | None]  = mapped_column(Text, nullable=True)
    latitude:             Mapped[float | None] = mapped_column(Double, nullable=True)
    longitude:            Mapped[float | None] = mapped_column(Double, nullable=True)
    coordinates_verified: Mapped[bool]         = mapped_column(Boolean, nullable=False, default=False)
    description:          Mapped[str | None]   = mapped_column(Text, nullable=True)
    people_involved:      Mapped[str | None]   = mapped_column(Text, nullable=True)
    priority_suggestion:  Mapped[str | None]   = mapped_column(String(30), nullable=True)
    status:               Mapped[str]          = mapped_column(String(20), nullable=False, default="new")
    needs_human_review:   Mapped[bool]         = mapped_column(Boolean, nullable=False, default=False)
    assigned_to:          Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    possible_duplicate_of: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    created_at:  Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at:  Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    call_session:   Mapped["CallSession | None"]   = relationship("CallSession", back_populates="incident")
    assignee:       Mapped["Profile | None"]        = relationship("Profile", back_populates="assigned_incidents", foreign_keys=[assigned_to])
    transcripts:    Mapped[list["Transcript"]]      = relationship("Transcript", back_populates="incident", cascade="all, delete-orphan")
    ai_analyses:    Mapped[list["AIAnalysis"]]      = relationship("AIAnalysis", back_populates="incident", cascade="all, delete-orphan")
    actions:        Mapped[list["IncidentAction"]]  = relationship("IncidentAction", back_populates="incident", cascade="all, delete-orphan")
    duplicate_original: Mapped["Incident | None"]  = relationship("Incident", remote_side="Incident.id", foreign_keys=[possible_duplicate_of])

    __table_args__ = (
        CheckConstraint(
            "incident_type IN ('road_accident','medical_emergency','fire','natural_disaster','crime_security','other_unknown')",
            name="ck_incidents_type"
        ),
        CheckConstraint(
            "priority_suggestion IN ('critical_review','urgent_review','routine_review','uncertain_incomplete')",
            name="ck_incidents_priority"
        ),
        CheckConstraint(
            "status IN ('new','reviewing','verified','resolved','closed')",
            name="ck_incidents_status"
        ),
    )

    def __repr__(self) -> str:
        return f"<Incident id={self.id} type={self.incident_type!r} status={self.status!r}>"


# ---------------------------------------------------------------------------
# Transcript
# ---------------------------------------------------------------------------
class Transcript(Base):
    __tablename__ = "transcripts"

    id:              Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id:     Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
    )
    transcript_text: Mapped[str]        = mapped_column(Text, nullable=False, default="")
    speech_model:    Mapped[str | None] = mapped_column(Text, nullable=True)
    language:        Mapped[str | None] = mapped_column(String(10), nullable=True)
    created_at:      Mapped[datetime]   = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    incident: Mapped["Incident"] = relationship("Incident", back_populates="transcripts")

    def __repr__(self) -> str:
        return f"<Transcript id={self.id} incident={self.incident_id} model={self.speech_model!r}>"


# ---------------------------------------------------------------------------
# AIAnalysis
# ---------------------------------------------------------------------------
class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id:                  Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id:         Mapped[uuid.UUID]   = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
    )
    model_name:          Mapped[str | None]  = mapped_column(Text, nullable=True)
    summary:             Mapped[str | None]  = mapped_column(Text, nullable=True)
    extracted_json:      Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    category_suggestion: Mapped[str | None]  = mapped_column(String(30), nullable=True)
    priority_suggestion: Mapped[str | None]  = mapped_column(String(30), nullable=True)
    needs_human_review:  Mapped[bool]        = mapped_column(Boolean, nullable=False, default=False)
    missing_information: Mapped[list[str]]   = mapped_column(ARRAY(Text), nullable=False, default=list)
    uncertainties:       Mapped[list[str]]   = mapped_column(ARRAY(Text), nullable=False, default=list)
    created_at:          Mapped[datetime]    = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    incident: Mapped["Incident"] = relationship("Incident", back_populates="ai_analyses")

    def __repr__(self) -> str:
        return f"<AIAnalysis id={self.id} incident={self.incident_id} model={self.model_name!r}>"


# ---------------------------------------------------------------------------
# IncidentAction
# ---------------------------------------------------------------------------
class IncidentAction(Base):
    __tablename__ = "incident_actions"

    id:          Mapped[uuid.UUID]      = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID]      = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
    )
    operator_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    action_type: Mapped[str]            = mapped_column(String(30), nullable=False)
    notes:       Mapped[str | None]     = mapped_column(Text, nullable=True)
    old_status:  Mapped[str | None]     = mapped_column(String(20), nullable=True)
    new_status:  Mapped[str | None]     = mapped_column(String(20), nullable=True)
    created_at:  Mapped[datetime]       = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    incident: Mapped["Incident"] = relationship("Incident", back_populates="actions")
    operator: Mapped["Profile | None"] = relationship("Profile", back_populates="actions")

    __table_args__ = (
        CheckConstraint(
            "action_type IN ('status_change','field_edit','note_added','assignment','priority_override','duplicate_flagged','coordinates_verified')",
            name="ck_incident_actions_type"
        ),
    )

    def __repr__(self) -> str:
        return f"<IncidentAction id={self.id} type={self.action_type!r} incident={self.incident_id}>"
