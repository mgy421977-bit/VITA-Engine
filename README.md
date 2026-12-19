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

## Türkiye Yeşil Taksonomisi and TR ETS (2026)

VITA Engine now treats the **Türkiye Yeşil Taksonomisi Yönetmeliği** (24 September 2026, Official Gazette No. 33380) and the **Türkiye Emisyon Ticaret Sistemi Yönetmeliği** (27 August 2026, Official Gazette No. 33353) as active regulatory boundaries.

The Green Taxonomy boundary models the six environmental objectives and the three cumulative alignment conditions:
1. significant contribution to at least one environmental objective,
2. do no significant harm to the other objectives,
3. minimum social safeguards.

The engine intentionally fails closed when activity-level technical screening criteria are not present in a verified catalog. It does not invent conformity conclusions.

The TR ETS pre-assessment distinguishes the regulation's capacity categories:
- Category A: up to and including 50,000 tCO2e/year — not in the ETS scope on the capacity screen alone.
- Category B: above 50,000 and up to 500,000 tCO2e/year — expert/activity-annex review required.
- Category C: above 500,000 tCO2e/year — expert/activity-annex review required.

Both outputs are **pre-assessments**, not legal permits, formal verification opinions, or final regulatory determinations.

## TEP and Emissions Compliance Engine

The `compliance/` package converts company/facility energy consumption to TEP, evaluates energy-manager thresholds, performs a preliminary TR ETS scope check, and produces a remediation roadmap.

Electricity TEP conversion follows `3.6 MJ/kWh ÷ 41.868 MJ/TEP`. Natural gas and other fuels require a validated coefficient or lower heating value instead of a silent generic assumption.

Emission factors are versioned by year and connection point. If a factor is unavailable for a requested year, VITA returns an explicit error instead of silently substituting another year. TR ETS coverage remains subject to expert validation where activity annexes or transition provisions are involved.

## Contribution

Developed for Vitavolt Global engineering and commercial teams.

## License

© 2026 Vitavolt Global Enerji İnşaat Taahüt Ltd. Şti.

**🚀 VITA Engine ile sürdürülebilir geleceği tasarlayalım!**

## VITA Quick Feasibility — local prototype

A local-only browser demonstrator is available in `vita_quick_feasibility_app.py`. It binds to loopback (`127.0.0.1`) and does not expose a public web service.

```bash
pip install -r requirements.txt
python vita_quick_feasibility_app.py
```

Open `http://127.0.0.1:8765`. Enter roof area, consumption and catalog product codes. Finance outputs require explicit capex, tariff and annual self-consumption; CO2 requires an explicit applicable factor. Leave these optional fields blank to see a technical-only estimate. The result includes a structured customer-facing preliminary report and raw JSON. Use “Yazdır / PDF olarak kaydet” to print or save the report as PDF. The output is preliminary and requires engineering review.
