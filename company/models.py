"""Company profile models for progressive, multi-role and multi-sector profiling."""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Literal
from uuid import uuid4

ProfileStage = Literal[
    "PROFILE_CREATED",
    "IDENTITY_MINIMUM_COMPLETE",
    "BUSINESS_CONTEXT_COMPLETE",
    "TRADE_CONTEXT_COMPLETE",
    "FACILITY_CONTEXT_COMPLETE",
    "PRODUCT_CONTEXT_COMPLETE",
    "CALCULATION_READY",
]

AB_TRADE_RELATION_TYPES = frozenset({"EU_EXPORTER", "EU_IMPORTER", "EU_CUSTOMER", "EU_SUPPLIER"})


@dataclass(frozen=True)
class Company:
    tenant_id: str
    company_id: str
    legal_name: str
    country: str
    trade_name: str | None = None
    tax_or_registry_id: str | None = None
    active: bool = True
    profile_version: int = 1

    def __post_init__(self) -> None:
        if not self.tenant_id.strip() or not self.company_id.strip():
            raise ValueError("Tenant ve firma kimliği zorunludur.")
        if not self.legal_name.strip() or not self.country.strip():
            raise ValueError("Tüzel kişi adı ve ülke zorunludur.")
        if self.profile_version < 1:
            raise ValueError("Profil sürümü 1 veya daha büyük olmalıdır.")


@dataclass(frozen=True)
class CompanyRole:
    tenant_id: str
    company_id: str
    role_code: str
    valid_from: str | None = None
    valid_to: str | None = None
    source: str = "user_input"
    status: str = "active"


@dataclass(frozen=True)
class CompanySector:
    tenant_id: str
    company_id: str
    sector_code: str
    sector_name: str
    is_primary: bool = False
    valid_from: str | None = None
    valid_to: str | None = None


@dataclass(frozen=True)
class CompanyTradeRelation:
    tenant_id: str
    company_id: str
    relation_type: str
    counterparty_country: str | None = None
    product_group: str | None = None
    cn_code: str | None = None
    annual_volume: float | None = None
    currency: str | None = None
    reporting_period: str | None = None
    verification_status: str = "unknown"
    relation_id: str = field(default_factory=lambda: f"trade-{uuid4().hex}")

    def __post_init__(self) -> None:
        if self.annual_volume is None:
            return
        if isinstance(self.annual_volume, bool) or not isinstance(self.annual_volume, (int, float)):
            raise ValueError("Yıllık ticari hacim sayısal bir değer olmalıdır.")
        if not math.isfinite(self.annual_volume) or self.annual_volume < 0:
            raise ValueError("Yıllık ticari hacim sonlu, sayısal ve negatif olmayan bir değer olmalıdır.")

    @property
    def is_ab_trade(self) -> bool:
        return self.relation_type in AB_TRADE_RELATION_TYPES


@dataclass(frozen=True)
class CompanyModuleNeed:
    tenant_id: str
    company_id: str
    module_code: str
    priority: str = "normal"
    status: str = "requested"


@dataclass(frozen=True)
class ProfileProgress:
    tenant_id: str
    company_id: str
    stage: ProfileStage
    completed_fields: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    blocking_items: tuple[str, ...] = ()
    next_recommended_step: str = ""

    @property
    def calculation_ready(self) -> bool:
        return self.stage == "CALCULATION_READY" and not self.blocking_items
