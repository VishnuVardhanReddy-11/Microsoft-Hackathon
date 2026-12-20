from fastapi import APIRouter, Depends

from app.api.deps import any_user

from app.core.config import Settings, get_settings
from app.schemas.health import IntegrationsResponse, LivenessResponse
from app.services.health import run_integration_checks

router = APIRouter(prefix="/health", tags=["health"])
APP_VERSION = "0.1.0"


@router.get("", response_model=LivenessResponse)
async def liveness(settings: Settings = Depends(get_settings)) -> LivenessResponse:
    """Process liveness only; does not touch external services."""
    return LivenessResponse(status="ok", version=APP_VERSION, environment=settings.app_env)


@router.get("/integrations", response_model=IntegrationsResponse)
async def integrations(
    settings: Settings = Depends(get_settings), _user=Depends(any_user)
) -> IntegrationsResponse:
    """Live connectivity check for PostgreSQL, Hindsight and Gemini. Requires authentication."""
    return await run_integration_checks(settings)
