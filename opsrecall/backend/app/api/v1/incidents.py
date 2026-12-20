import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import admin_only, any_user, can_write
from app.database.session import get_session
from app.models import User
from app.models.enums import IncidentStatus, Severity
from app.schemas.incident import IncidentCreate, IncidentOut, IncidentPage, IncidentUpdate
from app.services import incidents as svc

router = APIRouter(prefix="/incidents", tags=["incidents"])
_NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")


@router.post("", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
async def create_incident(body: IncidentCreate, user: User = Depends(can_write),
                          session: AsyncSession = Depends(get_session)):
    incident = await svc.create(session, user, body)
    await session.commit()
    return incident


@router.get("", response_model=IncidentPage)
async def list_incidents(
    limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
    status_: IncidentStatus | None = Query(None, alias="status"), severity: Severity | None = None,
    user: User = Depends(any_user), session: AsyncSession = Depends(get_session),
):
    items, total = await svc.list_page(session, user.organization_id, limit=limit, offset=offset,
                                       status=status_, severity=severity)
    return IncidentPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/{incident_id}", response_model=IncidentOut)
async def get_incident(incident_id: uuid.UUID, user: User = Depends(any_user),
                       session: AsyncSession = Depends(get_session)):
    incident = await svc.get_for_org(session, user.organization_id, incident_id)
    if incident is None:
        raise _NOT_FOUND
    return incident


@router.patch("/{incident_id}", response_model=IncidentOut)
async def update_incident(incident_id: uuid.UUID, body: IncidentUpdate, user: User = Depends(can_write),
                          session: AsyncSession = Depends(get_session)):
    incident = await svc.get_for_org(session, user.organization_id, incident_id)
    if incident is None:
        raise _NOT_FOUND
    incident = await svc.update(session, user, incident, body)
    await session.commit()
    return incident


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_incident(incident_id: uuid.UUID, user: User = Depends(admin_only),
                          session: AsyncSession = Depends(get_session)):
    incident = await svc.get_for_org(session, user.organization_id, incident_id)
    if incident is None:
        raise _NOT_FOUND
    await svc.delete(session, user, incident)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
