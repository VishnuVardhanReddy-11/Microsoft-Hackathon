from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import admin_only
from app.core.security import hash_password
from app.database.session import get_session
from app.models import User
from app.schemas.auth import CreateUserRequest, UserOut
from app.services.audit import record_audit

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(body: CreateUserRequest, admin: User = Depends(admin_only),
                      session: AsyncSession = Depends(get_session)):
    """Admin adds a teammate to THEIR OWN organization (organization comes from the token, not the request)."""
    if await session.scalar(select(User.id).where(User.email == body.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    user = User(name=body.name.strip(), email=body.email, role=body.role,
                password_hash=await hash_password(body.password), organization_id=admin.organization_id)
    session.add(user)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    record_audit(session, organization_id=admin.organization_id, user_id=admin.id, action="user.create",
                 resource_type="user", resource_id=user.id)
    await session.commit()
    return user


@router.get("", response_model=list[UserOut])
async def list_users(admin: User = Depends(admin_only), session: AsyncSession = Depends(get_session)):
    rows = await session.scalars(select(User).where(User.organization_id == admin.organization_id).order_by(User.created_at))
    return list(rows)
