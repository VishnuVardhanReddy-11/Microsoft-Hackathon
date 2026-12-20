import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import Environment, IncidentStatus, Severity


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=20_000)
    environment: Environment
    severity: Severity = Severity.MEDIUM
    service_name: str | None = Field(default=None, max_length=200)

    @field_validator("title", "description")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be blank")
        return v


class IncidentUpdate(BaseModel):
    """Only user-editable fields. AI fields and confirmed_root_cause are deliberately absent:
    they can only be set by the analysis and verified-resolution flows."""
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1, max_length=20_000)
    environment: Environment | None = None
    severity: Severity | None = None
    service_name: str | None = Field(default=None, max_length=200)
    status: IncidentStatus | None = None

    @field_validator("status")
    @classmethod
    def _no_resolved(cls, v: IncidentStatus | None) -> IncidentStatus | None:
        if v == IncidentStatus.RESOLVED:
            raise ValueError("Use the resolve endpoint to resolve an incident")
        return v

    @model_validator(mode="after")
    def _non_empty(self) -> "IncidentUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        return self


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    organization_id: uuid.UUID
    title: str
    description: str
    severity: Severity
    status: IncidentStatus
    environment: Environment
    service_name: str | None
    incident_category: str | None
    ai_summary: str | None
    suspected_root_cause: str | None
    confirmed_root_cause: str | None
    confidence: float | None
    hindsight_bank_id: str
    created_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class IncidentPage(BaseModel):
    items: list[IncidentOut]
    total: int
    limit: int
    offset: int
