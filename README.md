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

## Unified Energy Transition Assessment

The `energy_transition/` package is the common assessment layer for turning individual engineering modules into a single transition study.

```
Company / Facility Data
        │
        ▼
EnergyTransitionEngine
        │
        ├── Baseline
        │   ├── Energy / TEP
        │   └── Scope 1/2 boundary
        │
        ├── Regulatory
        │   ├── Energy-manager rules
        │   ├── TR ETS pre-assessment
        │   └── Taxonomy boundary
        │
        ├── Opportunities
        │   ├── GES
        │   ├── BESS
        │   ├── Efficiency
        │   ├── EV
        │   ├── Water
        │   └── Carbon
        │
        ├── Scenarios
        │   ├── LOW
        │   ├── BALANCED
        │   └── HIGH
        │
        ├── Feasibility
        │   ├── Technical
        │   ├── Financial
        │   └── Regulatory
        │
        └── Roadmap
```

V1 intentionally does **not** invent CAPEX, OPEX, savings, payback, NPV, CO2 reduction, or technical sizing when the required calculation inputs/modules are missing. Such fields remain `None` and the feasibility layer records the missing inputs.

This creates the common contract required for the next calculation modules to plug into one assessment instead of producing isolated reports.

## Türkiye Yeşil Taksonomisi and TR ETS (2026)

VITA Engine now treats the **Türkiye Yeşil Taksonomisi Yönetmeliği** (24 September 2026, Official Gazette No. 33380) and the **Türkiye Emisyon Ticaret Sistemi Yönetmeliği** (27 August 2026, Official Gazette No. 33353) as active regulatory boundaries.

The Green Taxonomy boundary models the six environmental objectives and the three cumulative alignment conditions:
1. significant contribution to at least one environmental objective,
2. do no significant harm to the other objectives,
3. minimum social safeguards.

The engine intentionally fails closed when activity-level technical screening criteria are not present in a verified catalog. It does not invent conformity conclusions.

The TR ETS pre-assessment distinguishes the regulation's capacity categories:
- Category A: up to and including 50,000 tCO2e/year — a capacity band only; capacity alone does not establish exclusion. Annex I activity matching and the other scope conditions require review.
- Category B: above 50,000 and up to 500,000 tCO2e/year — expert/activity-annex review required.
- Category C: above 500,000 tCO2e/year — expert/activity-annex review required.

Both outputs are **pre-assessments**, not legal permits, formal verification opinions, or final regulatory determinations.

## TEP and Emissions Compliance Engine

The `compliance/` package converts company/facility energy consumption to TEP, evaluates energy-manager thresholds, performs a preliminary TR ETS scope check, and produces a remediation roadmap.

Electricity TEP conversion follows `3.6 MJ/kWh ÷ 41.868 MJ/TEP`. Natural gas and other fuels require a validated coefficient or lower heating value instead of a silent generic assumption.

Emission factors are versioned by year and connection point. If a factor is unavailable for a requested year, VITA returns an explicit error instead of silently substituting another year. TR ETS coverage remains subject to expert validation where activity annexes or transition provisions are involved.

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
- [x] Unified Energy Transition Assessment boundary
- [ ] Google Maps integration
- [ ] Roof analysis
- [ ] CRM integration

### VITA Engine v3.0
- [ ] AI-supported product selection
- [ ] Full project optimization
- [ ] Digital Twin
- [ ] VITA AI Assistant
- [ ] Full automated transition optimization

## Contribution

Developed for Vitavolt Global engineering and commercial teams.

## License

© 2026 Vitavolt Global Enerji İnşaat Taahüt Ltd. Şti.

**🚀 VITA Engine ile sürdürülebilir geleceği tasarlayalım!**
