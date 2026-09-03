"""Excel import/export for the VITA commercial catalog.

The column names intentionally match the existing Windows price-update template.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .price_catalog import PriceCatalog


PRICE_HEADERS = [
    "Anahtar", "Kategori", "Modül", "Ürün / kalem adı", "Birim",
    "Birim Fiyat (USD)", "Aktif", "Not",
]

PRODUCT_HEADERS = [
    "Product ID", "Kategori", "Marka", "Model", "Güç / Kapasite",
    "Birim", "Birim Fiyat", "Para Birimi", "Aktif", "Tedarikçi",
]


class ExcelCatalogImporter:
    @staticmethod
    def import_prices(path: str | Path, catalog: PriceCatalog) -> tuple[int, list[str]]:
        from openpyxl import load_workbook

        wb = load_workbook(path, data_only=True, read_only=True)
        ws = wb.active
        rows = list(ws.values)
        wb.close()
        if not rows:
            return 0, ["Excel dosyası boş."]
        headers = [str(x).strip() if x is not None else "" for x in rows[0]]
        missing = [h for h in PRICE_HEADERS[:6] if h not in headers]
        if missing:
            return 0, ["Eksik sütunlar: " + ", ".join(missing)]
        records = [dict(zip(headers, row)) for row in rows[1:] if any(v is not None for v in row)]
        return catalog.update_from_rows(records)


class ExcelCatalogExporter:
    @staticmethod
    def export_price_template(path: str | Path, catalog: PriceCatalog) -> None:
        from openpyxl import Workbook
        from openpyxl.styles import Font

        wb = Workbook()
        ws = wb.active
        ws.title = "Fiyatlar"
        ws.append(PRICE_HEADERS)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for item in catalog.items.values():
            ws.append([
                item.key, item.category, item.module, item.label, item.unit,
                item.price, "Evet" if item.active else "Hayır",
                "VITA fiyat kataloğu; fiyat alanı güncellenebilir.",
            ])
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        wb.save(path)

    @staticmethod
    def export_product_template(path: str | Path, products: list[dict[str, Any]]) -> None:
        from openpyxl import Workbook
        from openpyxl.styles import Font

        wb = Workbook()
        ws = wb.active
        ws.title = "Ürünler"
        ws.append(PRODUCT_HEADERS)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for p in products:
            power = p.get("power_w", p.get("power_kw", p.get("capacity_kwh", "")))
            unit = "W" if "power_w" in p else ("kW" if "power_kw" in p else "kWh")
            ws.append([
                p.get("code", ""), p.get("category", ""), p.get("brand", ""),
                p.get("model", ""), power, unit, p.get("price", p.get("price_try", "")),
                p.get("currency", "TRY"), "Evet" if p.get("active", True) else "Hayır",
                p.get("supplier", ""),
            ])
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        wb.save(path)
