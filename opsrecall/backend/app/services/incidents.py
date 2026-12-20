import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.memory.banks import bank_id_for_org
from app.models import Incident, IncidentEvent, User
from app.models.enums import IncidentStatus, Severity
from app.schemas.incident import IncidentCreate, IncidentUpdate
from app.services.audit import record_audit


def scoped(org_id: uuid.UUID):
    """The ONLY way routers build incident queries: always filtered by the caller's organization."""
    return select(Incident).where(Incident.organization_id == org_id)


async def get_for_org(session: AsyncSession, org_id: uuid.UUID, incident_id: uuid.UUID) -> Incident | None:
    """Returns None for both 'does not exist' and 'belongs to another org', so callers answer 404 either way
    and never reveal that a foreign incident exists."""
    return await session.scalar(scoped(org_id).where(Incident.id == incident_id))


async def create(session: AsyncSession, user: User, data: IncidentCreate) -> Incident:
    incident = Incident(
        organization_id=user.organization_id, hindsight_bank_id=bank_id_for_org(user.organization_id),
        created_by=user.id, title=data.title, description=data.description, environment=data.environment,
        severity=data.severity, service_name=data.service_name, status=IncidentStatus.OPEN,
    )
    session.add(incident)
    await session.flush()
    session.add(IncidentEvent(incident_id=incident.id, event_type="incident_created",
                              description=f"Incident created: {incident.title}", actor_id=user.id))
    record_audit(session, organization_id=user.organization_id, user_id=user.id,
                 action="incident.create", resource_type="incident", resource_id=incident.id)
    return incident


async def list_page(
    session: AsyncSession, org_id: uuid.UUID, *, limit: int, offset: int,
    status: IncidentStatus | None, severity: Severity | None,
) -> tuple[list[Incident], int]:
    q = scoped(org_id)
    if status:
        q = q.where(Incident.status == status)
    if severity:
        q = q.where(Incident.severity == severity)
    total = await session.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = (await session.scalars(q.order_by(Incident.created_at.desc(), Incident.id).limit(limit).offset(offset))).all()
    return list(rows), total


async def update(session: AsyncSession, user: User, incident: Incident, data: IncidentUpdate) -> Incident:
    changes = data.model_dump(exclude_unset=True)
    old_status = incident.status
    for field, value in changes.items():
        if value is None and field != "service_name":
            continue  # null only meaningful for clearing service_name
        setattr(incident, field, value)
    if "status" in changes and incident.status != old_status:
        session.add(IncidentEvent(incident_id=incident.id, event_type="status_changed", actor_id=user.id,
                                  description=f"Status changed from {old_status.value} to {incident.status.value}"))
    other = sorted(set(changes) - {"status"})
    if other:
        session.add(IncidentEvent(incident_id=incident.id, event_type="incident_updated", actor_id=user.id,
                                  description="Updated fields: " + ", ".join(other)))
    record_audit(session, organization_id=user.organization_id, user_id=user.id,
                 action="incident.update", resource_type="incident", resource_id=incident.id)
    await session.flush()
    await session.refresh(incident)
    return incident


async def delete(session: AsyncSession, user: User, incident: Incident) -> None:
    record_audit(session, organization_id=user.organization_id, user_id=user.id,
                 action="incident.delete", resource_type="incident", resource_id=incident.id)
    await session.delete(incident)
