from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.database.session import get_session
from app.models import User
from app.models.enums import Role

_bearer = HTTPBearer(auto_error=False)
_UNAUTH = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"}
)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer), session: AsyncSession = Depends(get_session)
) -> User:
    if creds is None:
        raise _UNAUTH
    user_id = decode_access_token(creds.credentials)
    if user_id is None:
        raise _UNAUTH
    user = await session.get(User, user_id)  # role, org and active flag always come from the DB
    if user is None or not user.is_active:
        raise _UNAUTH
    return user


def require_roles(*roles: Role):
    allowed = set(roles)

    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user

    return checker


# Capability tiers used across routers
any_user = get_current_user
can_write = require_roles(Role.ADMIN, Role.ENGINEER)
admin_only = require_roles(Role.ADMIN)
