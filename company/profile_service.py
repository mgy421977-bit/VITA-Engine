"""Tenant-aware company profile service for the foundation slice."""
from __future__ import annotations

from company.models import Company, CompanyModuleNeed, CompanyRole, CompanySector, CompanyTradeRelation, ProfileProgress
from core.repository.interfaces import CompanyProfileRepository, TenantIsolationError
from core.tenancy.models import CompanyAccess


class CompanyProfileService:
    def __init__(self, repository: CompanyProfileRepository) -> None:
        self.repository = repository

    def create_company(self, tenant_id: str, actor_user_id: str, company: Company) -> None:
        if company.tenant_id != tenant_id:
            raise TenantIsolationError("Firma başka bir tenant altında oluşturulamaz.")
        access = CompanyAccess(tenant_id, company.company_id, actor_user_id, "company_admin", actor_user_id)
        self.repository.create_company_with_access(tenant_id, company, access)

    def add_role(self, tenant_id: str, actor_user_id: str, role: CompanyRole) -> None:
        self._require_company_admin(tenant_id, actor_user_id, role.company_id)
        self.repository.add_role(tenant_id, role)

    def add_sector(self, tenant_id: str, actor_user_id: str, sector: CompanySector) -> None:
        self._require_company_admin(tenant_id, actor_user_id, sector.company_id)
        self.repository.add_sector(tenant_id, sector)

    def add_trade_relation(self, tenant_id: str, actor_user_id: str, relation: CompanyTradeRelation) -> None:
        self._require_company_admin(tenant_id, actor_user_id, relation.company_id)
        self.repository.add_trade_relation(tenant_id, relation)

    def add_module_need(self, tenant_id: str, actor_user_id: str, need: CompanyModuleNeed) -> None:
        self._require_company_admin(tenant_id, actor_user_id, need.company_id)
        self.repository.add_module_need(tenant_id, need)

    def grant_company_access(self, tenant_id: str, actor_user_id: str, access: CompanyAccess) -> None:
        self._require_company_admin(tenant_id, actor_user_id, access.company_id)
        if access.tenant_id != tenant_id:
            raise TenantIsolationError("Erişim başka bir tenant için verilemez.")
        self.repository.grant_access(tenant_id, access)

    def profile_progress(self, tenant_id: str, actor_user_id: str, company_id: str) -> ProfileProgress:
        self._require_company_access(tenant_id, actor_user_id, company_id)
        company = self.repository.get_company(tenant_id, company_id)
        if company is None:
            raise TenantIsolationError("Firma bu tenant içinde bulunamadı.")
        counts = self.repository.count_profile_items(tenant_id, company_id)
        production_counts = self.repository.count_production_context(tenant_id, company_id)
        completed: list[str] = ["legal_name", "country"]
        missing: list[str] = []
        blockers: list[str] = []

        if counts["roles"]:
            completed.append("roles")
        else:
            missing.append("roles")
            blockers.append("roles")
        if counts["sectors"]:
            completed.append("sectors")
        else:
            missing.append("sectors")
            blockers.append("sectors")
        if counts["trade_relations"]:
            completed.append("trade_relations")
        if counts["ab_trade_relations"]:
            completed.append("ab_trade_relation")
        else:
            # AB trade context is progressive and recommended, not an identity blocker.
            missing.append("ab_trade_relation")

        production_fields = {
            "facilities": "tesis",
            "production_lines": "üretim hattı",
            "products": "ürün",
            "production_routes": "üretim rotası",
            "reporting_periods": "raporlama dönemi",
        }
        for field, label in production_fields.items():
            if production_counts[field]:
                completed.append(field)
            else:
                missing.append(field)

        identity_ready = not any(item in {"roles", "sectors"} for item in missing)
        if not identity_ready:
            stage = "PROFILE_CREATED"
            next_step = "Faaliyet rolü ve sektör bilgilerini tamamlayın"
        elif not counts["ab_trade_relations"]:
            stage = "IDENTITY_MINIMUM_COMPLETE"
            next_step = "AB ticari ilişkisi varsa ekleyin; yoksa tesis profilini oluşturun"
        else:
            stage = "TRADE_CONTEXT_COMPLETE"
            next_step = "Tesis ve üretim bağlamını ekleyin"
            missing_production = [production_fields[field] for field in production_fields if not production_counts[field]]
            if missing_production:
                next_step += ": " + ", ".join(missing_production)

        return ProfileProgress(
            tenant_id=tenant_id,
            company_id=company_id,
            stage=stage,
            completed_fields=tuple(completed),
            missing_fields=tuple(missing),
            blocking_items=tuple(dict.fromkeys(blockers)),
            next_recommended_step=next_step,
        )

    def _require_company_access(self, tenant_id: str, user_id: str, company_id: str) -> CompanyAccess:
        if self.repository.get_membership(tenant_id, user_id) is None:
            raise TenantIsolationError("Kullanıcının tenant üyeliği yok, pasif veya tenant askıya alınmış.")
        access = self.repository.get_access(tenant_id, company_id, user_id)
        if access is None or not access.active:
            raise TenantIsolationError("Kullanıcının firmaya erişimi yok veya pasif.")
        return access

    def _require_company_admin(self, tenant_id: str, user_id: str, company_id: str) -> None:
        access = self._require_company_access(tenant_id, user_id, company_id)
        if access.role != "company_admin":
            membership = self.repository.get_membership(tenant_id, user_id)
            if membership is None or membership.role != "tenant_admin":
                raise TenantIsolationError("Bu işlem için firma yöneticisi yetkisi gerekir.")
