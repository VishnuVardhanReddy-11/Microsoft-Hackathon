import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, UniqueConstraint, Uuid, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_col, enum_col, uuid_pk
from app.models.enums import (
    ActionType, AttemptResult, Environment, IncidentStatus, MemoryOpStatus, MemoryOpType, RecurrenceStatus,
    RiskLevel, Role, Severity, VerificationStatus,
)


class Organization(Base):
    __tablename__ = "organizations"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at_col()

    users: Mapped[list["User"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    incidents: Mapped[list["Incident"]] = relationship(back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)  # stored lower-cased
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(enum_col(Role, "role"), default=Role.ENGINEER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = created_at_col()

    organization: Mapped[Organization] = relationship(back_populates="users")


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="confidence_range"),
        Index("ix_incidents_org_created", "organization_id", "created_at"),
        Index("ix_incidents_org_status", "organization_id", "status"),
        Index("ix_incidents_org_severity", "organization_id", "severity"),
        Index("ix_incidents_org_service", "organization_id", "service_name"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[Severity] = mapped_column(enum_col(Severity, "severity"), default=Severity.MEDIUM)
    status: Mapped[IncidentStatus] = mapped_column(enum_col(IncidentStatus, "status"), default=IncidentStatus.OPEN)
    environment: Mapped[Environment] = mapped_column(enum_col(Environment, "environment"))
    service_name: Mapped[str | None] = mapped_column(String(200))
    incident_category: Mapped[str | None] = mapped_column(String(100))
    ai_summary: Mapped[str | None] = mapped_column(Text)
    suspected_root_cause: Mapped[str | None] = mapped_column(Text)   # AI hypothesis; never treated as fact
    confirmed_root_cause: Mapped[str | None] = mapped_column(Text)   # set only via verified resolution
    confidence: Mapped[float | None] = mapped_column(Float)
    hindsight_bank_id: Mapped[str] = mapped_column(String(200))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = created_at_col()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    organization: Mapped[Organization] = relationship(back_populates="incidents")
    events: Mapped[list["IncidentEvent"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    attempts: Mapped[list["TroubleshootingAttempt"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    resolutions: Mapped[list["Resolution"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    memory_operations: Mapped[list["MemoryOperation"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class IncidentEvent(Base):
    __tablename__ = "incident_events"
    __table_args__ = (Index("ix_incident_events_incident_ts", "incident_id", "timestamp"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"))
    event_type: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    timestamp: Mapped[datetime] = created_at_col()


class TroubleshootingAttempt(Base):
    __tablename__ = "troubleshooting_attempts"
    __table_args__ = (Index("ix_attempts_incident", "incident_id", "created_at"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"))
    description: Mapped[str] = mapped_column(Text)
    action_type: Mapped[ActionType] = mapped_column(enum_col(ActionType, "action_type"))
    result: Mapped[AttemptResult] = mapped_column(enum_col(AttemptResult, "result"))
    is_temporary: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    risk_level: Mapped[RiskLevel] = mapped_column(enum_col(RiskLevel, "risk_level"), default=RiskLevel.LOW)
    evidence: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = created_at_col()


class Resolution(Base):
    __tablename__ = "resolutions"
    __table_args__ = (
        CheckConstraint(
            "verification_status <> 'Verified' OR (verified_at IS NOT NULL AND verified_by IS NOT NULL)",
            name="verified_requires_actor",
        ),
        Index("ix_resolutions_incident", "incident_id"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"))
    root_cause: Mapped[str] = mapped_column(Text)
    resolution_description: Mapped[str] = mapped_column(Text)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        enum_col(VerificationStatus, "verification_status"), default=VerificationStatus.UNVERIFIED
    )
    verification_evidence: Mapped[str | None] = mapped_column(Text)
    recurrence_status: Mapped[RecurrenceStatus] = mapped_column(
        enum_col(RecurrenceStatus, "recurrence_status"), default=RecurrenceStatus.UNKNOWN
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = created_at_col()


class MemoryOperation(Base):
    __tablename__ = "memory_operations"
    __table_args__ = (
        # one retain/recall/reflect per idempotency key per incident -> safe retries (NULL keys are exempt)
        UniqueConstraint("incident_id", "operation_type", "idempotency_key", name="uq_memory_ops_idempotency"),
        Index("ix_memory_ops_incident", "incident_id", "created_at"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"))
    operation_type: Mapped[MemoryOpType] = mapped_column(enum_col(MemoryOpType, "operation_type"))
    status: Mapped[MemoryOpStatus] = mapped_column(enum_col(MemoryOpStatus, "memory_status"))
    external_reference: Mapped[str | None] = mapped_column(String(255))
    idempotency_key: Mapped[str | None] = mapped_column(String(200))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_col()


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_org_ts", "organization_id", "timestamp"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    # nullable + SET NULL so the audit trail outlives deleted orgs/users
    organization_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(64))
    resource_type: Mapped[str] = mapped_column(String(64))
    resource_id: Mapped[str | None] = mapped_column(String(64))
    timestamp: Mapped[datetime] = created_at_col()
