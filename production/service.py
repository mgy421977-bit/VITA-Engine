from __future__ import annotations
from datetime import date
from core.repository.interfaces import ProductionRepository, TenantIsolationError
from production.models import Process, Product, ProductionLine, ProductionRecord, ProductionRoute, ProductionRouteStep, ReportingPeriod

class ProductionService:
    def __init__(self, repository: ProductionRepository): self.repository = repository
    def _access(self, tenant_id: str, user_id: str, company_id: str, write: bool = False) -> None:
        membership = self.repository.get_membership(tenant_id, user_id)
        if membership is None: raise TenantIsolationError("Aktif tenant üyeliği gerekir.")
        access = self.repository.get_access(tenant_id, company_id, user_id)
        if access is None: raise TenantIsolationError("Firma erişimi yok.")
        if write and access.role not in ("company_admin", "facility_manager", "data_provider") and membership.role != "tenant_admin":
            raise TenantIsolationError("Üretim yazma yetkisi yok.")
    def add_line(self, tenant_id, user_id, line: ProductionLine): self._access(tenant_id,user_id,line.company_id,True); self.repository.save_production_line(tenant_id,line)
    def add_product(self, tenant_id, user_id, product: Product): self._access(tenant_id,user_id,product.company_id,True); self.repository.save_product(tenant_id,product)
    def add_process(self, tenant_id, user_id, process: Process): self._access(tenant_id,user_id,process.company_id,True); self.repository.save_process(tenant_id,process)
    def add_route(self, tenant_id, user_id, route: ProductionRoute): self._access(tenant_id,user_id,route.company_id,True); self.repository.save_route(tenant_id,route)
    def add_route_step(self, tenant_id, user_id, step: ProductionRouteStep): self._access(tenant_id,user_id,step.company_id,True); self.repository.save_route_step(tenant_id,step)
    def add_reporting_period(self, tenant_id, user_id, period: ReportingPeriod):
        self._access(tenant_id,user_id,period.company_id,True)
        self.repository.save_reporting_period(tenant_id,period)
    def add_record(self, tenant_id, user_id, record: ProductionRecord):
        self._access(tenant_id,user_id,record.company_id,True)
        line = self.repository.get_production_line(tenant_id,record.company_id,record.facility_id,record.production_line_id)
        route = self.repository.get_route(tenant_id,record.company_id,record.route_id)
        product = self.repository.get_product(tenant_id,record.company_id,record.product_id)
        period = self.repository.get_reporting_period(tenant_id,record.company_id,record.reporting_period_id)
        if not all((line, route, product, period)) or line.facility_id != record.facility_id or route.facility_id != record.facility_id or route.production_line_id != record.production_line_id:
            raise TenantIsolationError("Üretim kaydı ilişkileri aynı şirket/tesis/hat sınırında değil.")
        start, end = date.fromisoformat(period.start_date), date.fromisoformat(period.end_date)
        for value in (record.production_date, record.production_end_date):
            if value is not None and not (start <= date.fromisoformat(value) <= end):
                raise ValueError("Üretim tarihi raporlama dönemi içinde olmalıdır.")
        self.repository.save_production_record(tenant_id,record)
