# VITA Engine

**Vitavolt Intelligent Technical Assistant Engine**

An integrated engineering platform for renewable energy, water management, sustainability, carbon reduction, technical feasibility, and commercial proposal preparation.

## Slogan

**Engineering Intelligence for Sustainable Infrastructure**

## Product Architecture

```
VITA Engine
│
├── VITA Core
├── VITA Energy
│   ├── GES
│   ├── BESS
│   ├── Hybrid
│   ├── EV Charging
│   └── Microgrid
├── VITA Water
├── VITA Carbon
├── VITA Compliance
├── VITA Quote Engine
├── VITA Database Engine
├── VITA Report Engine
└── VITA AI
```

## Product / Price Catalog Contract

Technical product identity is separated from commercial pricing. Panel and inverter selection is **brand → model → technical specification**. Prices are maintained independently so a procurement-cost update does not require engineering-code changes.

The existing Windows Excel price-update workflow remains the compatibility contract. Product codes can be used in the `Anahtar` column; for example:

- `INV-HUA-100-001` → Huawei SUN2000-100KTL → 100 kW
- `PAN-ACS-620-001` → ACS Energy 620W Mono → 620 W

The current VITA procurement-cost example is **4,000 USD** for `INV-HUA-100-001`. This is a procurement cost, not a customer selling price. The selling price is calculated separately from overhead and margin rules.

## Windows Client Integration

The offline Windows client uses the same VITA catalog contract and ships with an offline snapshot of the product catalog. `vita_prices.json` remains the local commercial catalog and can be updated through the existing Excel template. GES calculations consume the selected catalog product code, technical power, and current procurement cost.

Manual mode keeps the user's selected products unchanged. Automatic mode evaluates the active catalog products subject to site, transformer, sizing, production, and financial constraints.

## Roadmap

### VITA Engine v1.0 (MVP)
- [x] GES Calculator
- [x] BESS Calculator
- [x] Rainwater Harvesting Calculator
- [x] Grey Water Calculator
- [x] Product Database
- [x] BOM Generator
- [x] Quote Generator
- [x] PDF Report

### VITA Engine v2.0
- [x] PVGIS / climate integration boundary
- [x] ROI and finance boundary
- [x] Product brand/model selection contract
- [x] Excel procurement-cost update contract
- [ ] Google Maps integration
- [ ] Roof analysis
- [ ] CRM integration

### VITA Engine v3.0
- [ ] AI-supported product selection
- [ ] Full project optimization
- [ ] Digital Twin
- [ ] VITA AI Assistant

## TEP and Emissions Compliance Engine

The `compliance/` package converts company/facility energy consumption to TEP, evaluates energy-manager thresholds, performs a preliminary TR ETS scope check, and produces a remediation roadmap.

Electricity TEP conversion follows `3.6 MJ/kWh ÷ 41.868 MJ/TEP`. Natural gas and other fuels require a validated coefficient or lower heating value instead of a silent generic assumption.

Emission factors are versioned by year and connection point. If a factor is unavailable for a requested year, VITA returns an explicit error instead of silently substituting another year. TR ETS coverage remains subject to expert validation where activity annexes or transition provisions are involved.

## Contribution

Developed for Vitavolt Global engineering and commercial teams.

## License

© 2026 Vitavolt Global Enerji İnşaat Taahüt Ltd. Şti.

**🚀 VITA Engine ile sürdürülebilir geleceği tasarlayalım!**


## Carbon, TR ETS and Green Taxonomy Core

The `compliance/sustainability_core.py` module provides a runnable deterministic core for:
- preliminary carbon estimates using exact-year emission factors from the current catalog;
- TR ETS readiness screening through the existing rules engine, with missing data preserved as UNKNOWN;
- separate EU Taxonomy and Turkish Green Taxonomy checklist assessments with evidence references and explicit framework versions.

**Boundary:** the taxonomy implementation is a generic screening checklist, not a complete official criteria catalogue and not a formal alignment opinion. Even a fully answered checklist remains `POTENTIALLY_ALIGNED_REQUIRES_EXPERT_VERIFICATION`. Official criteria and applicable versions must be verified by a qualified reviewer. No live ANNE AI/VITA Intelligence integration or production API is claimed.

See [Carbon, ETS and Taxonomy Core](docs/CARBON_ETS_TAXONOMY_CORE.md) and [ANNE Integration Contract](docs/ANNE_INTEGRATION_CONTRACT.md). Run `python -m pytest -q` to execute tests.

## ANNE AI / VITA-Engine adapter (v1 integration seam)

A validated in-process adapter is available at `api/anne_adapter.py`. It exposes an allow-list of `carbon_assess`, `tr_ets_precheck`, and `taxonomy_screen` operations through `handle_anne_request(request)`, preserves deterministic domain outputs, and always sets `human_review_required: true`.

Run tests with `python -m pytest -q`. The adapter is callable from Python but is **not yet connected to a running ANNE tool registry/runtime** and is not a network API. See [the adapter contract](docs/ANNE_INTEGRATION_CONTRACT.md) before integrating it into a deployed runtime.

