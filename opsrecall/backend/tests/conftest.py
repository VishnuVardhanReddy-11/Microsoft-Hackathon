import os
import secrets

# Must be set before the app is imported.
os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(48))
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://opsrecall:opsrecall@localhost:5432/opsrecall_test"
)
assert TEST_DB_URL.rsplit("/", 1)[-1].endswith("_test"), "refusing to run tests against a non-test database"
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["AUTH_RATE_LIMIT"] = "1000/minute"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.core.rate_limit import limiter  # noqa: E402
from app.database.session import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402


def alembic_config() -> Config:
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "alembic"))
    cfg.attributes["url"] = TEST_DB_URL
    return cfg


@pytest.fixture(scope="session", autouse=True)
def _database():
    """Create the test DB if missing, then build the schema with the real Alembic migrations."""
    url = make_url(TEST_DB_URL)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        if not c.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}):
            c.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()
    eng = create_engine(TEST_DB_URL)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    eng.dispose()
    command.upgrade(alembic_config(), "head")
    yield


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    eng = create_engine(TEST_DB_URL)
    with eng.begin() as c:
        names = ", ".join(t.name for t in Base.metadata.sorted_tables)
        c.execute(text(f"TRUNCATE {names} CASCADE"))
    eng.dispose()
    limiter.reset()


@pytest.fixture
async def engine():
    eng = create_async_engine(TEST_DB_URL, poolclass=NullPool)
    yield eng
    await eng.dispose()


@pytest.fixture
async def db(engine):
    async with async_sessionmaker(engine, expire_on_commit=False)() as s:
        yield s


@pytest.fixture
async def client(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async def _session():
        async with maker() as s:
            yield s

    app.dependency_overrides[get_session] = _session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


PASSWORD = "correct-horse-battery"


async def register(client, email="alice@acme.com", org="Acme"):
    r = await client.post("/api/v1/auth/register", json={
        "name": email.split("@")[0], "email": email, "password": PASSWORD, "organization_name": org})
    assert r.status_code == 201, r.text
    body = r.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


async def add_user(client, admin_headers, email, role):
    r = await client.post("/api/v1/users", headers=admin_headers, json={
        "name": email.split("@")[0], "email": email, "password": PASSWORD, "role": role})
    assert r.status_code == 201, r.text
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


INCIDENT = {"title": "DB pool exhausted", "description": "FATAL: remaining connection slots are reserved",
            "environment": "production", "severity": "High", "service_name": "orders-api"}
