# API (implemented so far) — base path `/api/v1`

Errors: `{"detail": ...}` for expected errors (validation errors never echo submitted values);
`{"error":"internal_error","request_id":...}` for unexpected ones. Auth: `Authorization: Bearer <jwt>`.

| Method & path | Access | Notes |
|---|---|---|
| GET /health | public | Process liveness. |
| GET /health/integrations | any user | PostgreSQL / Hindsight / Gemini status. |
| POST /auth/register | public, rate-limited | Creates a **new** org + its first user (admin). |
| POST /auth/login | public, rate-limited | Identical 401 for unknown email vs wrong password. |
| GET /auth/me | any user | User + organization. |
| POST /users, GET /users | admin | Admin adds/lists users in their own org only. |
| POST /incidents | admin, engineer | Org and Hindsight bank come from the token, never the request. |
| GET /incidents | any user | `limit` (1-100), `offset`, `status`, `severity`. |
| GET /incidents/{id} | any user | 404 for other orgs' incidents (existence not revealed). |
| PATCH /incidents/{id} | admin, engineer | Cannot set AI fields, confirmed root cause, or `Resolved`. |
| DELETE /incidents/{id} | admin | Cascades events/attempts/resolutions/memory ops. |

Roles: **admin** everything; **engineer** create/update; **viewer** read-only.
