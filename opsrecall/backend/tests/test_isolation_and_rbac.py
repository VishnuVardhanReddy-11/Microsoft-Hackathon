import uuid

from sqlalchemy import select

from app.models import AuditLog, Incident, IncidentEvent
from tests.conftest import INCIDENT, add_user, register


async def _two_orgs(client):
    a, _ = await register(client, "alice@acme.com", "Acme")
    b, _ = await register(client, "bob@globex.com", "Globex")
    return a, b


async def test_org_cannot_read_update_or_delete_another_orgs_incident(client):
    a, b = await _two_orgs(client)
    inc = (await client.post("/api/v1/incidents", headers=a, json=INCIDENT)).json()
    url = f"/api/v1/incidents/{inc['id']}"

    assert (await client.get(url, headers=b)).status_code == 404
    assert (await client.patch(url, headers=b, json={"title": "pwned"})).status_code == 404
    assert (await client.delete(url, headers=b)).status_code == 404
    # indistinguishable from a random id: existence must not leak
    ghost = await client.get(f"/api/v1/incidents/{uuid.uuid4()}", headers=b)
    assert (await client.get(url, headers=b)).json() == ghost.json()
    # owner still has it, unchanged
    mine = await client.get(url, headers=a)
    assert mine.status_code == 200 and mine.json()["title"] == INCIDENT["title"]


async def test_list_and_counts_only_include_own_org(client):
    a, b = await _two_orgs(client)
    for _ in range(3):
        await client.post("/api/v1/incidents", headers=a, json=INCIDENT)
    await client.post("/api/v1/incidents", headers=b, json={**INCIDENT, "title": "globex only"})
    ra = (await client.get("/api/v1/incidents", headers=a)).json()
    rb = (await client.get("/api/v1/incidents", headers=b)).json()
    assert ra["total"] == 3 and len(ra["items"]) == 3
    assert rb["total"] == 1 and rb["items"][0]["title"] == "globex only"


async def test_client_cannot_choose_organization_or_bank(client):
    a, b = await _two_orgs(client)
    org_b = (await client.get("/api/v1/auth/me", headers=b)).json()["organization_id"]
    r = await client.post("/api/v1/incidents", headers=a, json={**INCIDENT, "organization_id": org_b,
                                                               "hindsight_bank_id": "opsrecall-org-x"})
    inc = r.json()
    me_a = (await client.get("/api/v1/auth/me", headers=a)).json()
    assert inc["organization_id"] == me_a["organization_id"] != org_b
    assert inc["hindsight_bank_id"] == f"opsrecall-org-{me_a['organization_id']}"


async def test_admin_adds_user_only_to_own_org_and_other_admin_cannot_see_them(client):
    a, b = await _two_orgs(client)
    await add_user(client, a, "eng@acme.com", "engineer")
    assert {u["email"] for u in (await client.get("/api/v1/users", headers=a)).json()} == {"alice@acme.com", "eng@acme.com"}
    assert {u["email"] for u in (await client.get("/api/v1/users", headers=b)).json()} == {"bob@globex.com"}


async def test_rbac_matrix(client):
    admin, _ = await register(client)
    eng = await add_user(client, admin, "eng@acme.com", "engineer")
    viewer = await add_user(client, admin, "view@acme.com", "viewer")
    inc = (await client.post("/api/v1/incidents", headers=eng, json=INCIDENT)).json()
    url = f"/api/v1/incidents/{inc['id']}"

    assert (await client.post("/api/v1/incidents", headers=viewer, json=INCIDENT)).status_code == 403
    assert (await client.get(url, headers=viewer)).status_code == 200            # viewers can read
    assert (await client.patch(url, headers=viewer, json={"title": "x"})).status_code == 403
    assert (await client.patch(url, headers=eng, json={"title": "renamed"})).status_code == 200
    assert (await client.delete(url, headers=eng)).status_code == 403            # delete is admin-only
    assert (await client.post("/api/v1/users", headers=eng, json={
        "name": "n", "email": "n@acme.com", "password": "correct-horse-battery"})).status_code == 403
    assert (await client.get("/api/v1/users", headers=viewer)).status_code == 403
    assert (await client.delete(url, headers=admin)).status_code == 204
    assert (await client.get(url, headers=admin)).status_code == 404


async def test_patch_cannot_touch_ai_or_verified_fields_or_resolve(client):
    h, _ = await register(client)
    inc = (await client.post("/api/v1/incidents", headers=h, json=INCIDENT)).json()
    url = f"/api/v1/incidents/{inc['id']}"
    for body in ({"confirmed_root_cause": "forged"}, {"ai_summary": "x"}, {"organization_id": str(uuid.uuid4())},
                 {"status": "Resolved"}, {}):
        assert (await client.patch(url, headers=h, json=body)).status_code == 422, body
    ok = await client.patch(url, headers=h, json={"status": "Investigating"})
    assert ok.status_code == 200 and ok.json()["confirmed_root_cause"] is None


async def test_events_and_audit_recorded(client, db):
    h, user = await register(client)
    inc = (await client.post("/api/v1/incidents", headers=h, json=INCIDENT)).json()
    await client.patch(f"/api/v1/incidents/{inc['id']}", headers=h, json={"status": "Mitigated"})
    types = set((await db.scalars(select(IncidentEvent.event_type))).all())
    assert {"incident_created", "status_changed"} <= types
    actions = set((await db.scalars(select(AuditLog.action))).all())
    assert {"incident.create", "incident.update"} <= actions


async def test_delete_cascades_children(client, db):
    h, _ = await register(client)
    inc = (await client.post("/api/v1/incidents", headers=h, json=INCIDENT)).json()
    await client.delete(f"/api/v1/incidents/{inc['id']}", headers=h)
    assert await db.scalar(select(IncidentEvent.id)) is None
    assert await db.scalar(select(Incident.id)) is None
    assert await db.scalar(select(AuditLog.id).where(AuditLog.action == "incident.delete")) is not None


async def test_pagination_and_filters(client):
    h, _ = await register(client)
    for i in range(5):
        await client.post("/api/v1/incidents", headers=h, json={**INCIDENT, "severity": "Critical" if i < 2 else "Low"})
    page = (await client.get("/api/v1/incidents?limit=2&offset=1", headers=h)).json()
    assert page["total"] == 5 and len(page["items"]) == 2
    assert (await client.get("/api/v1/incidents?severity=Critical", headers=h)).json()["total"] == 2
    assert (await client.get("/api/v1/incidents?limit=1000", headers=h)).status_code == 422
