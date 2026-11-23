"""Tenant-bound identity and company access domain models.

Tenant is the hard data-security boundary. CompanyAccess is explicit even when
users have a tenant membership, so consulting access remains least-privilege.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal

TenantStatus = Literal["active", "suspended"]
MembershipRole = Literal["tenant_admin", "tenant_member", "consultant"]
CompanyAccessRole = Literal["company_admin", "facility_manager", "data_provider", "reviewer", "read_only"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Tenant:
    tenant_id: str
    name: str
    status: TenantStatus = "active"
    created_at: str = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not self.tenant_id.strip() or not self.name.strip():
            raise ValueError("Tenant kimliği ve adı zorunludur.")


@dataclass(frozen=True)
class User:
    user_id: str
    email: str
    display_name: str
    active: bool = True
    created_at: str = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not self.user_id.strip() or not self.email.strip() or not self.display_name.strip():
            raise ValueError("Kullanıcı kimliği, e-posta ve görünen ad zorunludur.")


@dataclass(frozen=True)
class TenantMembership:
    tenant_id: str
    user_id: str
    role: MembershipRole
    active: bool = True
    created_at: str = field(default_factory=utc_now)


@dataclass(frozen=True)
class CompanyAccess:
    tenant_id: str
    company_id: str
    user_id: str
    role: CompanyAccessRole
    granted_by: str
    active: bool = True
    created_at: str = field(default_factory=utc_now)


@dataclass(frozen=True)
class AccessScope:
    """Explicit scope for future facility-level restrictions.

    The first slice stores company-wide access. Facility restrictions are kept
    nullable so the model can become narrower without breaking the contract.
    """

    company_id: str
    facility_ids: tuple[str, ...] = ()

    @property
    def company_wide(self) -> bool:
        return not self.facility_ids
