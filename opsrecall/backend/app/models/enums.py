from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    ENGINEER = "engineer"
    VIEWER = "viewer"


class Severity(StrEnum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class IncidentStatus(StrEnum):
    OPEN = "Open"
    INVESTIGATING = "Investigating"
    MITIGATED = "Mitigated"
    RESOLVED = "Resolved"  # reachable only through the resolve flow, never a plain PATCH


class Environment(StrEnum):
    PRODUCTION = "production"
    STAGING = "staging"
    DEVELOPMENT = "development"
    OTHER = "other"


class ActionType(StrEnum):
    DIAGNOSTIC = "diagnostic"
    CONFIG_CHANGE = "config_change"
    COMMAND = "command"
    ROLLBACK = "rollback"
    WORKAROUND = "workaround"
    OTHER = "other"


class AttemptResult(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    PARTIAL = "partial"
    INCONCLUSIVE = "inconclusive"


class RiskLevel(StrEnum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class VerificationStatus(StrEnum):
    UNVERIFIED = "Unverified"
    VERIFIED = "Verified"
    REJECTED = "Rejected"


class RecurrenceStatus(StrEnum):
    UNKNOWN = "Unknown"
    NOT_RECURRED = "NotRecurred"
    RECURRED = "Recurred"


class MemoryOpType(StrEnum):
    RETAIN = "retain"
    RECALL = "recall"
    REFLECT = "reflect"


class MemoryOpStatus(StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
