from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings

# Keyed by client IP. Behind a reverse proxy, run uvicorn with --proxy-headers and a trusted forwarded-allow-ips
# so this sees the real client address.
limiter = Limiter(key_func=get_remote_address)


def auth_limit() -> str:
    return get_settings().auth_rate_limit
