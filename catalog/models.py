"""Domain models for products and prices.

The catalog is deliberately independent from the calculation engine so that
commercial data can be updated without changing engineering formulas.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class CatalogProduct:
    code: str
    brand: str
    model: str
    category: str
    specifications: dict[str, Any] = field(default_factory=dict)
    active: bool = True
    supplier: str | None = None
    warranty_years: float | None = None
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    @property
    def power_w(self) -> float | None:
        value = self.specifications.get("power_w")
        return float(value) if value is not None else None

    @property
    def power_kw(self) -> float | None:
        value = self.specifications.get("power_kw")
        return float(value) if value is not None else None

    @property
    def capacity_kwh(self) -> float | None:
        value = self.specifications.get("capacity_kwh")
        return float(value) if value is not None else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "brand": self.brand,
            "model": self.model,
            "category": self.category,
            **self.specifications,
            "active": self.active,
            "supplier": self.supplier,
            "warranty_years": self.warranty_years,
            "updated_at": self.updated_at,
        }


@dataclass
class PriceItem:
    key: str
    label: str
    unit: str = "adet"
    price: float = 0.0
    currency: str = "USD"
    category: str = "OTHER"
    module: str = "GENERAL"
    active: bool = True
    source: str = "VITA"
    effective_date: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()
