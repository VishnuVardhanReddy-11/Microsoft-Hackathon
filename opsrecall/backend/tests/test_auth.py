import uuid
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.models import AuditLog, Organization, User
from tests.conftest import PASSWORD, register


async def test_register_creates_org_and_admin(client, db):
    headers, user = await register(client, "Alice@Acme.com ", "Acme")
    assert user["role"] == "admin" and user["email"] == "alice@acme.com"
    assert (await db.scalar(select(Organization).where(Organization.name == "Acme"))) is not None
    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["organization"]["name"] == "Acme"


async def test_password_is_stored_as_argon2id_hash(client, db):
    await register(client)
    stored = await db.scalar(select(User.password_hash))
    assert stored.startswith("$argon2id$") and PASSWORD not in stored


async def test_duplicate_email_rejected_case_insensitively(client):
    await register(client, "alice@acme.com")
    r = await client.post("/api/v1/auth/register", json={
        "name": "x", "email": "ALICE@acme.com", "password": PASSWORD, "organization_name": "Other"})
    assert r.status_code == 409


async def test_login_success_and_failure_are_indistinguishable(client):
    await register(client)
    ok = await client.post("/api/v1/auth/login", json={"email": "alice@acme.com", "password": PASSWORD})
    assert ok.status_code == 200 and ok.json()["token_type"] == "bearer"
    bad_pw = await client.post("/api/v1/auth/login", json={"email": "alice@acme.com", "password": "wrong-password"})
    no_user = await client.post("/api/v1/auth/login", json={"email": "nobody@acme.com", "password": PASSWORD})
    assert bad_pw.status_code == no_user.status_code == 401
    assert bad_pw.json() == no_user.json()


async def test_login_audit_trail(client, db):
    await register(client)
    await client.post("/api/v1/auth/login", json={"email": "alice@acme.com", "password": "wrong-password"})
    await client.post("/api/v1/auth/login", json={"email": "alice@acme.com", "password": PASSWORD})
    actions = set((await db.scalars(select(AuditLog.action))).all())
    assert {"auth.register", "auth.login_failed", "auth.login"} <= actions


async def test_missing_malformed_tampered_and_expired_tokens_rejected(client):
    headers, user = await register(client)
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    assert (await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"})).status_code == 401

    tampered = headers["Authorization"][:-3] + "abc"
    assert (await client.get("/api/v1/auth/me", headers={"Authorization": tampered})).status_code == 401

    s = get_settings()
    now = datetime.now(timezone.utc)
    expired = jwt.encode({"sub": user["id"], "iss": s.jwt_issuer, "iat": now - timedelta(hours=2),
                          "exp": now - timedelta(hours=1)}, s.jwt_secret.get_secret_value(), algorithm="HS256")
    assert (await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})).status_code == 401

    wrong_key = jwt.encode({"sub": user["id"], "iss": s.jwt_issuer, "iat": now, "exp": now + timedelta(hours=1)},
                           "x" * 40, algorithm="HS256")
    assert (await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {wrong_key}"})).status_code == 401

    none_alg = jwt.encode({"sub": user["id"], "iss": s.jwt_issuer, "iat": now, "exp": now + timedelta(hours=1)},
                          None, algorithm="none")
    assert (await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {none_alg}"})).status_code == 401


async def test_token_for_deleted_or_deactivated_user_rejected(client, db):
    headers, user = await register(client)
    u = await db.get(User, uuid.UUID(user["id"]))
    u.is_active = False
    await db.commit()
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 401
    r = await client.post("/api/v1/auth/login", json={"email": "alice@acme.com", "password": PASSWORD})
    assert r.status_code == 401
