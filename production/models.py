"""Tenant-safe production structure models; no emission or CBAM logic."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
import math


def _required(*values: str) -> None:
    if any(not value.strip() for value in values):
        raise ValueError("Kimlik ve ad alanları zorunludur.")


def _quantity(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} sayısal olmalıdır.")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{label} sonlu ve negatif olmayan bir değer olmalıdır.")
    return float(value)


@dataclass(frozen=True)
class ProductionLine:
    tenant_id: str
    company_id: str
    facility_id: str
    production_line_id: str
    line_name: str
    line_code: str
    production_type: str
    capacity_value: float | None = None
    capacity_unit: str | None = None
    status: str = "active"

    def __post_init__(self) -> None:
        _required(self.tenant_id, self.company_id, self.facility_id, self.production_line_id, self.line_name, self.line_code, self.production_type)
        if self.capacity_value is not None:
            _quantity(self.capacity_value, "Kapasite")


@dataclass(frozen=True)
class Product:
    tenant_id: str
    company_id: str
    product_id: str
    product_name: str
    product_code: str
    product_category: str
    unit_of_measure: str
    cn_code: str | None = None
    description: str | None = None
    status: str = "active"

    def __post_init__(self) -> None:
        _required(self.tenant_id, self.company_id, self.product_id, self.product_name, self.product_code, self.product_category, self.unit_of_measure)


@dataclass(frozen=True)
class Process:
    tenant_id: str
    company_id: str
    process_id: str
    process_code: str
    process_name: str
    process_category: str
    description: str | None = None
    status: str = "active"

    def __post_init__(self) -> None:
        _required(self.tenant_id, self.company_id, self.process_id, self.process_code, self.process_name, self.process_category)


@dataclass(frozen=True)
class ProductionRoute:
    tenant_id: str
    company_id: str
    facility_id: str
    production_line_id: str
    route_id: str
    route_name: str
    route_code: str
    status: str = "active"

    def __post_init__(self) -> None:
        _required(self.tenant_id, self.company_id, self.facility_id, self.production_line_id, self.route_id, self.route_name, self.route_code)


@dataclass(frozen=True)
class ProductionRouteStep:
    tenant_id: str
    company_id: str
    route_id: str
    process_id: str
    step_order: int
    description: str | None = None

    def __post_init__(self) -> None:
        _required(self.tenant_id, self.company_id, self.route_id, self.process_id)
        if isinstance(self.step_order, bool) or not isinstance(self.step_order, int) or self.step_order < 1:
            raise ValueError("Rota adım sırası pozitif tam sayı olmalıdır.")


@dataclass(frozen=True)
class ReportingPeriod:
    tenant_id: str
    company_id: str
    reporting_period_id: str
    period_name: str
    start_date: str
    end_date: str
    status: str = "active"

    def __post_init__(self) -> None:
        _required(self.tenant_id, self.company_id, self.reporting_period_id, self.period_name, self.start_date, self.end_date)
        start, end = date.fromisoformat(self.start_date), date.fromisoformat(self.end_date)
        if start > end:
            raise ValueError("Raporlama dönemi başlangıcı bitişinden sonra olamaz.")


@dataclass(frozen=True)
class ProductionRecord:
    tenant_id: str
    company_id: str
    facility_id: str
    production_line_id: str
    product_id: str
    route_id: str
    reporting_period_id: str
    production_record_id: str
    production_quantity: float
    unit_of_measure: str
    production_date: str | None = None
    production_end_date: str | None = None
    status: str = "active"

    def __post_init__(self) -> None:
        _required(self.tenant_id, self.company_id, self.facility_id, self.production_line_id, self.product_id, self.route_id, self.reporting_period_id, self.production_record_id, self.unit_of_measure)
        _quantity(self.production_quantity, "Üretim miktarı")
        if self.production_date and self.production_end_date:
            if date.fromisoformat(self.production_date) > date.fromisoformat(self.production_end_date):
                raise ValueError("Üretim tarih aralığı geçersiz.")
        elif self.production_date:
            date.fromisoformat(self.production_date)
        elif self.production_end_date:
            date.fromisoformat(self.production_end_date)
