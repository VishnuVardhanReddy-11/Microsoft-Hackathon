import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.rate_limit import auth_limit, limiter
from app.core.security import create_access_token, hash_password, needs_rehash, verify_password
from app.database.session import get_session
from app.models import Organization, User
from app.models.enums import Role
from app.schemas.auth import LoginRequest, MeResponse, RegisterRequest, TokenResponse, UserOut
from app.services.audit import record_audit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
_BAD_LOGIN = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password",
                           headers={"WWW-Authenticate": "Bearer"})


def _token_response(user: User) -> TokenResponse:
    token, ttl = create_access_token(user.id)
    return TokenResponse(access_token=token, expires_in=ttl, user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(auth_limit)
async def register(request: Request, body: RegisterRequest, session: AsyncSession = Depends(get_session)):
    """Creates a NEW organization and its first user, who becomes that organization's admin.
    Teammates are added by an admin via POST /users; nobody can self-join an existing organization."""
    if await session.scalar(select(User.id).where(User.email == body.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    org = Organization(name=body.organization_name.strip())
    user = User(name=body.name.strip(), email=body.email, role=Role.ADMIN,
                password_hash=await hash_password(body.password), organization=org)
    session.add_all([org, user])
    try:
        await session.flush()
    except IntegrityError:  # concurrent registration with the same email
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    record_audit(session, organization_id=org.id, user_id=user.id, action="auth.register",
                 resource_type="user", resource_id=user.id)
    await session.commit()
    return _token_response(user)


@router.post("/login", response_model=TokenResponse)
@limiter.limit(auth_limit)
async def login(request: Request, body: LoginRequest, session: AsyncSession = Depends(get_session)):
    user = await session.scalar(select(User).where(User.email == body.email))
    # Always run a verification (dummy hash if no such user) so response time doesn't reveal valid emails.
    ok = await verify_password(body.password, user.password_hash if user else None)
    if not (user and ok and user.is_active):
        if user:
            record_audit(session, organization_id=user.organization_id, user_id=user.id,
                         action="auth.login_failed", resource_type="user", resource_id=user.id)
            await session.commit()
        logger.warning("failed login attempt")  # no email/password in logs
        raise _BAD_LOGIN
    if needs_rehash(user.password_hash):
        user.password_hash = await hash_password(body.password)
    record_audit(session, organization_id=user.organization_id, user_id=user.id, action="auth.login",
                 resource_type="user", resource_id=user.id)
    await session.commit()
    return _token_response(user)


@router.get("/me", response_model=MeResponse)
async def me(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    org = await session.get(Organization, user.organization_id)
    return MeResponse.model_validate({**UserOut.model_validate(user).model_dump(), "organization": org},
                                     from_attributes=True)
