"""Commercial price catalog compatible with the Windows VITA price concept."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from .models import PriceItem


class PriceCatalog:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else Path("vita_prices.json")
        self.items: dict[str, PriceItem] = {}
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            return
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("VITA fiyat kataloğu sözlük formatında olmalıdır.")
        self.items.clear()
        for key, row in data.items():
            if isinstance(row, dict):
                self.items[key] = PriceItem(
                    key=key,
                    label=str(row.get("label", key)),
                    unit=str(row.get("unit", "adet")),
                    price=float(row.get("price", 0)),
                    currency=str(row.get("currency", "USD")),
                    category=str(row.get("category", "OTHER")),
                    module=str(row.get("module", "GENERAL")),
                    active=bool(row.get("active", True)),
                    source=str(row.get("source", "VITA")),
                    effective_date=row.get("effective_date"),
                )
            else:
                self.items[key] = PriceItem(key=key, label=key.replace("_", " ").title(), price=float(row))

    def get(self, key: str) -> PriceItem | None:
        return self.items.get(key)

    def set(self, key: str, price: float, **fields: Any) -> PriceItem:
        price = float(price)
        if price < 0:
            raise ValueError("Fiyat negatif olamaz.")
        old = self.items.get(key)
        item = PriceItem(
            key=key,
            label=str(fields.get("label", old.label if old else key)),
            unit=str(fields.get("unit", old.unit if old else "adet")),
            price=price,
            currency=str(fields.get("currency", old.currency if old else "USD")),
            category=str(fields.get("category", old.category if old else "OTHER")),
            module=str(fields.get("module", old.module if old else "GENERAL")),
            active=bool(fields.get("active", old.active if old else True)),
            source=str(fields.get("source", old.source if old else "VITA")),
            effective_date=str(fields.get("effective_date", date.today().isoformat())),
        )
        self.items[key] = item
        return item

    def update_from_rows(self, rows: list[dict[str, Any]]) -> tuple[int, list[str]]:
        updated, errors = 0, []
        for number, row in enumerate(rows, start=2):
            key = str(row.get("Anahtar", "")).strip()
            if not key:
                continue
            raw = row.get("Birim Fiyat (USD)")
            try:
                price = float(str(raw).replace(",", "."))
            except (TypeError, ValueError):
                errors.append(f"{number}. satır ({key}): fiyat sayısal değil")
                continue
            if price < 0:
                errors.append(f"{number}. satır ({key}): fiyat negatif olamaz")
                continue
            self.set(
                key, price,
                label=row.get("Ürün / kalem adı") or key,
                unit=row.get("Birim") or "adet",
                category=row.get("Kategori") or "OTHER",
                module=row.get("Modül") or "GENERAL",
                active=str(row.get("Aktif", "Evet")).strip().casefold() not in {"hayır", "hayir", "no", "0"},
                source="Excel",
            )
            updated += 1
        return updated, errors

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {key: item.to_dict() for key, item in sorted(self.items.items())}
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def as_legacy_prices(self) -> dict[str, float]:
        return {key: item.price for key, item in self.items.items()}
