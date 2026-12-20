import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from tests.conftest import PASSWORD, alembic_config, register


async def test_validation_errors_do_not_echo_submitted_values(client):
    r = await client.post("/api/v1/auth/register", json={
        "name": "a", "email": "a@b.com", "password": "short-pw", "organization_name": "Org"})
    assert r.status_code == 422
    assert "short-pw" not in r.text and "input" not in r.text


async def test_register_and_login_are_rate_limited(client):
    settings = get_settings()
    original = settings.auth_rate_limit
    settings.auth_rate_limit = "3/minute"
    try:
        codes = [(await client.post("/api/v1/auth/login", json={"email": "x@y.com", "password": PASSWORD})).status_code
                 for _ in range(5)]
    finally:
        settings.auth_rate_limit = original
    assert codes[:3] == [401, 401, 401] and codes[3:] == [429, 429]


async def test_unhandled_errors_do_not_leak_details(client, monkeypatch):
    from app.api.v1 import auth
    async def boom(*a, **k): raise RuntimeError("secret-internal-detail")
    monkeypatch.setattr(auth, "hash_password", boom)
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    # default transport re-raises server errors; we want the response a real client would receive
    async with AsyncClient(transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test") as c:
        r = await c.post("/api/v1/auth/register", json={
            "name": "a", "email": "a@b.com", "password": PASSWORD, "organization_name": "Org"})
    assert r.status_code == 500 and "secret-internal-detail" not in r.text and r.json()["error"] == "internal_error"


async def test_weak_jwt_secret_is_refused(monkeypatch):
    s = get_settings()
    from pydantic import SecretStr
    monkeypatch.setattr(s, "jwt_secret", SecretStr("change-me"))
    with pytest.raises(RuntimeError):
        s.assert_valid_secrets()


async def test_database_rejects_invalid_enum_and_unverified_as_verified(db):
    org = "00000000-0000-0000-0000-0000000000aa"
    await db.execute(text(f"INSERT INTO organizations(id,name) VALUES ('{org}','o')"))
    with pytest.raises(DBAPIError):
        await db.execute(text(f"INSERT INTO users(id,name,email,password_hash,role,organization_id) "
                              f"VALUES (gen_random_uuid(),'a','a@b.c','h','hacker','{org}')"))
    await db.rollback()
    await db.execute(text(f"INSERT INTO organizations(id,name) VALUES ('{org}','o')"))
    await db.execute(text(f"INSERT INTO incidents(id,organization_id,title,description,severity,status,environment,"
                          f"hindsight_bank_id) VALUES ('00000000-0000-0000-0000-0000000000bb','{org}','t','d',"
                          f"'High','Open','production','b')"))
    with pytest.raises(DBAPIError):  # Verified without verified_at/verified_by is impossible at the DB level
        await db.execute(text("INSERT INTO resolutions(id,incident_id,root_cause,resolution_description,"
                              "verification_status,recurrence_status) VALUES (gen_random_uuid(),"
                              "'00000000-0000-0000-0000-0000000000bb','rc','rd','Verified','Unknown')"))
    await db.rollback()


def test_migrations_match_models_and_roundtrip():
    cfg = alembic_config()
    command.check(cfg)                 # fails if models drifted from the migration
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.check(cfg)
