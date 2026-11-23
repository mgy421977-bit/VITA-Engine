from pathlib import Path

from catalog import ProductCatalog, PriceCatalog
from catalog.excel_catalog import ExcelCatalogExporter, ExcelCatalogImporter


def test_product_catalog_brand_and_model_selection():
    root = Path(__file__).resolve().parents[1] / "core" / "database" / "products"
    catalog = ProductCatalog(root)
    # The panel catalog now contains the Turkey-focused TOPCon range.
    # Keep this test aligned with the actual supported product records.
    assert "CW Enerji" in catalog.brands("panel")
    models = catalog.models("panel", "CW Enerji")
    assert models
    assert any(model.model == "M10 108TNB TOPCon" for model in models)
    assert "Huawei" in catalog.brands("inverter")


def test_price_catalog_update_and_roundtrip(tmp_path):
    path = tmp_path / "vita_prices.json"
    catalog = PriceCatalog(path)
    catalog.set("panel_test", 100, label="Test Panel", category="PANEL")
    catalog.save()

    loaded = PriceCatalog(path)
    assert loaded.get("panel_test").price == 100


def test_windows_price_template_roundtrip(tmp_path):
    json_path = tmp_path / "vita_prices.json"
    xlsx_path = tmp_path / "VITA_Birim_Fiyat_Sablonu.xlsx"
    catalog = PriceCatalog(json_path)
    catalog.set("panel_test", 123.45, label="Test Panel", category="PANEL")
    ExcelCatalogExporter.export_price_template(xlsx_path, catalog)

    imported = PriceCatalog(tmp_path / "imported.json")
    count, errors = ExcelCatalogImporter.import_prices(xlsx_path, imported)
    assert count == 1
    assert not errors
    assert imported.get("panel_test").price == 123.45
