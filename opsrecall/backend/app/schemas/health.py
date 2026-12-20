from enum import Enum

from pydantic import BaseModel


class IntegrationState(str, Enum):
    OK = "ok"
    UNCONFIGURED = "unconfigured"
    UNAVAILABLE = "unavailable"


class IntegrationStatus(BaseModel):
    name: str
    status: IntegrationState
    detail: str | None = None  # short, non-sensitive reason; never raw exception text
    latency_ms: int | None = None


class LivenessResponse(BaseModel):
    status: str
    version: str
    environment: str


class IntegrationsResponse(BaseModel):
    overall: IntegrationState
    integrations: list[IntegrationStatus]
