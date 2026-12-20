# OpsRecall architecture

```
React (Vite, Tailwind, Recharts)  --/api/v1-->  FastAPI  --+--> PostgreSQL   (system of record)
        no secrets in browser                              +--> Gemini       (reasoning; structured JSON)
                                                           +--> Hindsight    (persistent memory; bank per org)
```

The backend is the only component that holds credentials or talks to Gemini/Hindsight.

## Key decisions
| Decision | Rationale |
|---|---|
| Async end to end (SQLAlchemy asyncio + psycopg3, `Hindsight.a*` methods, `genai` `client.aio`) | The Hindsight client docs say to prefer `a`-prefixed methods inside async frameworks like FastAPI. |
| PostgreSQL is the system of record; Hindsight is derived memory | Incidents survive any Hindsight/Gemini outage. A memory is "saved" only after Hindsight confirms it (tracked in `memory_operations`). |
| Two separate LLM configs | The app's Gemini client (`GEMINI_*`) and the Hindsight server's own LLM (`HINDSIGHT_API_LLM_*`) are independent. |
| Tailwind v4 via `@tailwindcss/vite` | v4 is CSS-configured; no `tailwind.config.js` is needed (theme tokens live in `src/index.css`). |

## Memory design (to be validated against a live Hindsight server in Phase 3)
Mapped to verified SDK signatures (`hindsight-client` 1.3.3):

- **Isolation:** one bank per organization, `bank_id = opsrecall-org-<org_uuid>`, created with `acreate_bank(...)`. Recall never takes a bank id from the client.
- **Retain:** `aretain(bank_id, content, timestamp, context, document_id, metadata, tags)`. Planned idempotency key: `document_id = incident-<uuid>`, so a retried request targets the same document. *Whether re-retaining a document id replaces or duplicates must be tested (`update_mode`).*
- **Lifecycle via tags:** `verification:unverified | verified | failed-attempt | workaround`. Only `verified` outcomes are retained as solutions; failed attempts are retained but tagged so they are never presented as fixes. Raw AI hypotheses are not retained as facts.
- **Recall:** `arecall(bank_id, query, types, tags, tags_match, budget)`; results expose `text`, `document_id`, `metadata`, `tags`, so every match traces to an originating incident.
- **Reflect:** `areflect(bank_id, query, ...)` only for pattern synthesis (user-triggered, plus after N newly verified incidents), not on every request.

## Roadmap
1. **Architecture & setup** (this phase)
2. Database & auth: models, Alembic, Argon2, JWT, RBAC, org isolation, audit log
3. Hindsight service: bank provisioning, retain/recall/reflect, retries, idempotency, cross-session test
4. Gemini: structured analysis schema, redaction, prompt-injection-safe prompts
5. Incident intelligence: recall → grounded recommendations → feedback → learning
6. Frontend pages (dashboard, workspace, explorer, analytics, settings)
7. Testing & security review against real integrations
8. Seed data, docs, Docker, deployment notes

## Open issues carried forward
- Deleting an incident removes PostgreSQL rows but not memories already retained in Hindsight. Decide in Phase 3/5 (delete by `document_id`, or retain-only with a tombstone).
- Raw incident text/logs are stored unredacted in PostgreSQL; redaction runs before anything leaves for Gemini/Hindsight (Phase 4).
- JWT is kept in `sessionStorage` (XSS trade-off); consider httpOnly cookies + CSRF protection before production.
- No refresh tokens or logout-everywhere yet; access tokens expire after `JWT_EXPIRE_MINUTES`.
