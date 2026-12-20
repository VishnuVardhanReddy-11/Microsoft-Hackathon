# Database schema (migration `0001_initial_schema`)

All primary keys are UUIDs. Enums are stored as VARCHAR with CHECK constraints (the database rejects invalid values).
Tenancy: `organizations` is the tenant root; `users` and `incidents` carry `organization_id`; every other table
reaches its tenant through `incident_id`.

| Table | Purpose / notable constraints |
|---|---|
| organizations | Tenant root. |
| users | `email` unique (lower-cased), Argon2id `password_hash`, `role` in admin/engineer/viewer, `is_active`. |
| incidents | Severity/status/environment enums; `confidence` CHECK 0..1; `suspected_root_cause` (AI hypothesis) is separate from `confirmed_root_cause` (verified only); `hindsight_bank_id` derived from the org. Indexes on (org, created_at/status/severity/service). |
| incident_events | Timeline; index (incident, timestamp). Cascade-deleted with the incident. |
| troubleshooting_attempts | action_type, result (succeeded/failed/partial/inconclusive), `is_temporary`, risk_level. |
| resolutions | **CHECK:** `Verified` requires `verified_at` and `verified_by`, so an unverified resolution can never be stored as verified. |
| memory_operations | retain/recall/reflect log with status; UNIQUE (incident, operation_type, `idempotency_key`) for retry-safe retention. |
| audit_logs | Org/user FKs are `SET NULL` so the trail survives deletions. |

Workflow: `cd backend && alembic upgrade head`. Tests build the schema from this migration and run `alembic check`
to fail if the models drift from it.
