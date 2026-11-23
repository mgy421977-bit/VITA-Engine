"""Tenant-aware company profile service for the foundation slice."""
from __future__ import annotations

from company.models import Company, CompanyModuleNeed, CompanyRole, CompanySector, CompanyTradeRelation, ProfileProgress
from core.repository.sqlite import SQLiteRepository, TenantIsolationError
from core.tenancy.models import CompanyAccess


class CompanyProfileService:
    def __init__(self, repository: SQLiteRepository) -> None:
        self.repository = repository

    def create_company(self, tenant_id: str, actor_user_id: str, company: Company) -> None:
        self._require_membership(tenant_id, actor_user_id)
        if company.tenant_id != tenant_id:
            raise TenantIsolationError("Firma başka bir tenant altında oluşturulamaz.")
        self.repository.save_company(tenant_id, company)
        self.repository.grant_access(
            tenant_id,
            CompanyAccess(tenant_id, company.company_id, actor_user_id, "company_admin", actor_user_id),
        )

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
        roles = self.repository.connection.execute(
            "SELECT COUNT(*) AS count FROM company_roles WHERE tenant_id=? AND company_id=? AND status='active'",
            (tenant_id, company_id),
        ).fetchone()["count"]
        sectors = self.repository.connection.execute(
            "SELECT COUNT(*) AS count FROM company_sectors WHERE tenant_id=? AND company_id=?",
            (tenant_id, company_id),
        ).fetchone()["count"]
        trade_relations = self.repository.connection.execute(
            "SELECT COUNT(*) AS count FROM company_trade_relations WHERE tenant_id=? AND company_id=?",
            (tenant_id, company_id),
        ).fetchone()["count"]
        completed: list[str] = ["legal_name", "country"]
        missing: list[str] = []
        blockers: list[str] = []
        if roles:
            completed.append("roles")
        else:
            missing.append("roles")
        if sectors:
            completed.append("sectors")
        else:
            missing.append("sectors")
        if trade_relations:
            completed.append("ab_trade_relation")
        else:
            missing.append("ab_trade_relation")

        identity_missing = [item for item in missing if item in {"roles", "sectors"}]
        if not identity_missing:
            stage = "IDENTITY_MINIMUM_COMPLETE"
        else:
            stage = "PROFILE_CREATED"
            blockers.extend(identity_missing)
        if stage == "IDENTITY_MINIMUM_COMPLETE" and "ab_trade_relation" not in missing:
            stage = "TRADE_CONTEXT_COMPLETE"
        if stage == "IDENTITY_MINIMUM_COMPLETE":
            blockers.extend(missing)
        if stage == "TRADE_CONTEXT_COMPLETE":
            blockers.extend(["facilities", "products", "activity_data"])
        return ProfileProgress(
            tenant_id=tenant_id,
            company_id=company_id,
            stage=stage,
            completed_fields=tuple(completed),
            missing_fields=tuple(missing),
            blocking_items=tuple(dict.fromkeys(blockers)),
            next_recommended_step=("AB ticari ilişkisini ekleyin" if "ab_trade_relation" in missing
                                  else "Tesis ve ürün bağlamını ekleyin"),
        )

    def _require_membership(self, tenant_id: str, user_id: str) -> None:
        membership = self.repository.get_membership(tenant_id, user_id)
        if membership is None or not membership.active:
            raise TenantIsolationError("Kullanıcının tenant üyeliği yok veya pasif.")

    def _require_company_access(self, tenant_id: str, user_id: str, company_id: str) -> CompanyAccess:
        self._require_membership(tenant_id, user_id)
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
