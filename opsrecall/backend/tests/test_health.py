import pytest

from app.schemas.health import IntegrationState
from app.services import health as health_service
from tests.conftest import register


async def test_liveness_is_public(client):
    r = await client.get("/api/v1/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert "X-Request-ID" in r.headers


async def test_integrations_requires_auth(client):
    assert (await client.get("/api/v1/health/integrations")).status_code == 401


async def test_integrations_report_states_without_leaking_errors(client, monkeypatch):
    headers, _ = await register(client)

    async def ok(): return None
    async def boom(): raise RuntimeError("postgresql://user:SECRETPASS@host/db refused")
    async def unconfigured(): raise health_service._Unconfigured("GEMINI_API_KEY is not set")

    monkeypatch.setattr(health_service, "check_database", boom)
    monkeypatch.setattr(health_service, "check_hindsight", lambda s: ok())
    monkeypatch.setattr(health_service, "check_gemini", lambda s: unconfigured())

    r = await client.get("/api/v1/health/integrations", headers=headers)
    assert r.status_code == 200
    by_name = {i["name"]: i for i in r.json()["integrations"]}
    assert by_name["database"]["status"] == IntegrationState.UNAVAILABLE
    assert by_name["hindsight"]["status"] == IntegrationState.OK
    assert by_name["gemini"]["status"] == IntegrationState.UNCONFIGURED
    assert r.json()["overall"] == IntegrationState.UNAVAILABLE
    assert "SECRETPASS" not in r.text
