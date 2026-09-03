# VITA Catalog v1

This package is the commercial/product data boundary for VITA Engine.

## Design rules

1. The existing Windows Excel price-update template remains the compatibility contract.
2. Product identity is separate from price identity.
3. Panel, inverter and battery selection is brand -> model -> technical specification.
4. Prices can be updated without changing engineering formulas.
5. Unknown/invalid prices are rejected rather than silently converted.
6. External/live data belongs outside the deterministic calculation core.

## Selection examples

```python
from catalog import ProductCatalog

catalog = ProductCatalog()

panel_brands = catalog.brands("panel")
inverter_brands = catalog.brands("inverter")

panels = catalog.models("panel", panel_brands[0]) if panel_brands else []
inverters = catalog.models("inverter", inverter_brands[0]) if inverter_brands else []
```

## Excel compatibility

The price sheet keeps the Windows column names:

- `Anahtar`
- `Kategori`
- `Modül`
- `Ürün / kalem adı`
- `Birim`
- `Birim Fiyat (USD)`
- `Aktif`
- `Not`

This means the Windows workflow can remain the reference workflow while the engine moves from hard-coded `PRICES` toward a catalog service.
