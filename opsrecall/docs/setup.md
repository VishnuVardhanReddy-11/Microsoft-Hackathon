# Local setup (Phase 1)

Prerequisites: Python 3.11+, Node 20+, PostgreSQL 16 (or Docker), a Gemini API key.

```bash
cp .env.example .env            # fill in values; JWT_SECRET is required (>= 32 chars)

# 1. Database (+ Hindsight) via Docker
docker compose up -d postgres
docker compose up -d hindsight   # needs HINDSIGHT_API_LLM_API_KEY in .env

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head            # create the schema
pytest                          # uses a separate opsrecall_test database (auto-created; needs CREATEDB)
uvicorn app.main:app --reload --port 8000

# 3. Frontend
cd ../frontend
npm install
npm test
npm run dev                      # http://localhost:5173
```

Verify: `curl localhost:8000/api/v1/health/integrations`, or open the System status page.
Expected states: `ok` (reachable), `unconfigured` (missing key), `unavailable` (configured but failing).

## Notes (Phase 2)
- The first screen is now a login/registration page. Register creates your organization and makes you its admin.
- Tests run against a real PostgreSQL (`TEST_DATABASE_URL`, default `.../opsrecall_test`); the name must end in `_test`.
- Behind a reverse proxy, run uvicorn with `--proxy-headers` so rate limiting sees real client IPs.
