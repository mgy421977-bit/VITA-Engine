from __future__ import annotations
from core.repository.interfaces import ProductionRepository, TenantIsolationError
from core.tenancy.models import CompanyAccess
from facility.models import Facility

class FacilityService:
    def __init__(self, repository: ProductionRepository): self.repository = repository
    def create(self, tenant_id: str, actor_user_id: str, facility: Facility) -> None:
        self._write_access(tenant_id, actor_user_id, facility.company_id)
        if facility.tenant_id != tenant_id: raise TenantIsolationError("Tesis başka tenant'a yazılamaz.")
        self.repository.save_facility(tenant_id, facility)
    def get(self, tenant_id: str, actor_user_id: str, company_id: str, facility_id: str) -> Facility | None:
        self._read_access(tenant_id, actor_user_id, company_id)
        return self.repository.get_facility(tenant_id, company_id, facility_id)
    def _read_access(self, tenant_id: str, user_id: str, company_id: str) -> CompanyAccess:
        if self.repository.get_membership(tenant_id, user_id) is None: raise TenantIsolationError("Aktif tenant üyeliği gerekir.")
        access = self.repository.get_access(tenant_id, company_id, user_id)
        if access is None: raise TenantIsolationError("Firma erişimi yok.")
        return access
    def _write_access(self, tenant_id: str, user_id: str, company_id: str) -> None:
        access = self._read_access(tenant_id, user_id, company_id)
        if access.role not in ("company_admin", "facility_manager", "data_provider") and self.repository.get_membership(tenant_id, user_id).role != "tenant_admin":
            raise TenantIsolationError("Tesis yazma yetkisi yok.")
