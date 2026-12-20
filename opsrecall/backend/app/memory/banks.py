import uuid


def bank_id_for_org(organization_id: uuid.UUID) -> str:
    """Deterministic per-tenant Hindsight bank. Derived server-side from the authenticated user's
    organization, never from client input, so one tenant can never address another's memories."""
    return f"opsrecall-org-{organization_id}"
