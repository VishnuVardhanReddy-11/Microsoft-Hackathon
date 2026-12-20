import asyncio
import logging
import time
from collections.abc import Awaitable, Callable

from google import genai
from google.genai import types as genai_types
from hindsight_client import Hindsight
from sqlalchemy import text

from app.core.config import Settings
from app.database.session import get_engine
from app.schemas.health import IntegrationsResponse, IntegrationState, IntegrationStatus

logger = logging.getLogger(__name__)
CHECK_TIMEOUT = 8.0


async def _timed(name: str, fn: Callable[[], Awaitable[str | None]]) -> IntegrationStatus:
    start = time.perf_counter()
    try:
        detail = await asyncio.wait_for(fn(), timeout=CHECK_TIMEOUT)
        state = IntegrationState.OK
    except _Unconfigured as exc:
        return IntegrationStatus(name=name, status=IntegrationState.UNCONFIGURED, detail=str(exc))
    except asyncio.TimeoutError:
        state, detail = IntegrationState.UNAVAILABLE, "timed out"
    except Exception:  # full error goes to server logs only
        logger.exception("health check failed: %s", name)
        state, detail = IntegrationState.UNAVAILABLE, "check failed (see server logs)"
    return IntegrationStatus(
        name=name, status=state, detail=detail, latency_ms=int((time.perf_counter() - start) * 1000)
    )


class _Unconfigured(Exception):
    pass


async def check_database() -> str | None:
    async with get_engine().connect() as conn:
        await conn.execute(text("SELECT 1"))
    return None


async def check_hindsight(settings: Settings) -> str | None:
    key = settings.hindsight_api_key.get_secret_value() or None
    client = Hindsight(
        base_url=settings.hindsight_base_url, api_key=key, timeout=CHECK_TIMEOUT, max_attempts=1
    )
    try:
        version = await client.aget_version()
        return f"api_version={version.api_version}"
    finally:
        await client.aclose()


async def check_gemini(settings: Settings) -> str | None:
    key = settings.gemini_api_key.get_secret_value()
    if not key:
        raise _Unconfigured("GEMINI_API_KEY is not set")
    client = genai.Client(
        api_key=key, http_options=genai_types.HttpOptions(timeout=int(CHECK_TIMEOUT * 1000))
    )
    # Confirms both that the key works and that the configured model exists.
    model = await client.aio.models.get(model=settings.gemini_model)
    return f"model={model.name}"


async def run_integration_checks(settings: Settings) -> IntegrationsResponse:
    results = await asyncio.gather(
        _timed("database", check_database),
        _timed("hindsight", lambda: check_hindsight(settings)),
        _timed("gemini", lambda: check_gemini(settings)),
    )
    if all(r.status == IntegrationState.OK for r in results):
        overall = IntegrationState.OK
    elif any(r.status == IntegrationState.UNAVAILABLE for r in results):
        overall = IntegrationState.UNAVAILABLE
    else:
        overall = IntegrationState.UNCONFIGURED
    return IntegrationsResponse(overall=overall, integrations=list(results))
