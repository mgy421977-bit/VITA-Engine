"""Tenant-scoped facility domain models."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Facility:
    tenant_id: str
    company_id: str
    facility_id: str
    facility_name: str
    country: str
    city: str | None = None
    address: str | None = None
    facility_type: str = "industrial"
    status: str = "active"
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not all(value.strip() for value in (self.tenant_id, self.company_id, self.facility_id, self.facility_name, self.country)):
            raise ValueError("Tenant, firma, tesis kimliği, tesis adı ve ülke zorunludur.")
