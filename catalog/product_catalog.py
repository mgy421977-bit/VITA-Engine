"""Product catalog with brand/model selection support."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .models import CatalogProduct


class ProductCatalog:
    CATEGORY_FILES = {
        "panel": "panels.json",
        "inverter": "inverters.json",
        "battery": "batteries.json",
    }

    def __init__(self, products_dir: str | Path | None = None):
        root = Path(products_dir) if products_dir else Path(__file__).resolve().parent.parent / "core" / "database" / "products"
        self.products_dir = root
        self.products: dict[str, CatalogProduct] = {}
        self.load()

    def load(self) -> None:
        self.products.clear()
        if not self.products_dir.exists():
            return
        for path in sorted(self.products_dir.glob("*.json")):
            try:
                rows = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for row in rows if isinstance(rows, list) else []:
                code = str(row.get("code", "")).strip()
                if not code:
                    continue
                known = {"code", "brand", "model", "category", "active", "supplier", "warranty_years", "updated_at"}
                specs = {k: v for k, v in row.items() if k not in known}
                self.products[code] = CatalogProduct(
                    code=code,
                    brand=str(row.get("brand", "")).strip(),
                    model=str(row.get("model", "")).strip(),
                    category=str(row.get("category", "")).strip().lower(),
                    specifications=specs,
                    active=bool(row.get("active", True)),
                    supplier=row.get("supplier"),
                    warranty_years=row.get("warranty_years"),
                    updated_at=str(row.get("updated_at") or CatalogProduct.__dataclass_fields__["updated_at"].default_factory()),
                )

    def get(self, code: str) -> CatalogProduct | None:
        return self.products.get(code)

    def list(self, category: str | None = None, active_only: bool = True) -> list[CatalogProduct]:
        items = list(self.products.values())
        if category:
            items = [p for p in items if p.category == category.lower()]
        if active_only:
            items = [p for p in items if p.active]
        return sorted(items, key=lambda p: (p.brand.lower(), p.model.lower(), p.code))

    def brands(self, category: str, active_only: bool = True) -> list[str]:
        return sorted({p.brand for p in self.list(category, active_only) if p.brand})

    def models(self, category: str, brand: str, active_only: bool = True) -> list[CatalogProduct]:
        brand_key = brand.strip().casefold()
        return [p for p in self.list(category, active_only) if p.brand.casefold() == brand_key]

    def find(self, category: str, brand: str | None = None, model: str | None = None) -> list[CatalogProduct]:
        items = self.list(category)
        if brand:
            items = [p for p in items if p.brand.casefold() == brand.strip().casefold()]
        if model:
            items = [p for p in items if p.model.casefold() == model.strip().casefold()]
        return items

    def add_or_update(self, product: CatalogProduct) -> None:
        self.products[product.code] = product

    def all(self) -> Iterable[CatalogProduct]:
        return self.list(active_only=False)
