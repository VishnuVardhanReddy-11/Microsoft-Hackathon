import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


def record_audit(
    session: AsyncSession, *, organization_id: uuid.UUID | None, user_id: uuid.UUID | None,
    action: str, resource_type: str, resource_id: object | None = None,
) -> None:
    """Adds an audit row to the caller's transaction, so it commits or rolls back with the action itself."""
    session.add(AuditLog(
        organization_id=organization_id, user_id=user_id, action=action,
        resource_type=resource_type, resource_id=str(resource_id) if resource_id is not None else None,
    ))
