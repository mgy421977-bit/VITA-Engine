# VITA Engine

**Vitavolt Intelligent Technical Assistant Engine**

An integrated engineering and cognitive platform for renewable energy, water management, sustainability, carbon reduction, technical feasibility, calculation, scenario analysis and commercial proposal preparation.

## Slogan

**Engineering Intelligence for Sustainable Infrastructure**

## Cognitive Architecture

The Windows client adds a local-first cognitive layer inspired by the ANNE Core architecture without modifying the existing VITA calculation modules.

```text
VITA Engine
│
├── VITA Core / Calculators
├── Cognitive Engine (ANNE-adapted architecture)
│   ├── Context
│   ├── Local Memory
│   ├── Problem Routing
│   ├── Decision Support
│   └── Human Decision Layer
├── MITOS boundary (research / simulation)
├── Privacy & Permission Gate
├── Knowledge-ID / provenance boundary
└── Future distributed knowledge network
```

The cognitive layer does not replace engineering calculations. It orchestrates them and can progressively add research, evidence, simulation and scenario workflows.

## Privacy-first contribution model

VITA is local-first. On first launch, the user is explicitly asked whether they want to contribute anonymized, shareable knowledge to the community knowledge network.

- Contribution is opt-in.
- Private files and confidential institutional data are not automatically shared.
- Potential personal identifiers are filtered before a contribution package is created.
- The proposed Knowledge-ID includes provenance and share scope.
- The user is shown the contribution before it can be marked shareable.
- This prototype does not transmit contributions to a remote network yet.
- Privacy, consent, data minimization and applicable data-protection requirements must be reviewed before production deployment.

**Şahsi belgeleriniz için Şahsi Dosyalar klasörünü tercih ediniz.**

## Windows Client

Run from source:

```powershell
python desktop/vita_engine_app.py
```

Build a standalone Windows executable:

```powershell
pip install -r desktop/requirements.txt
pyinstaller --noconfirm --clean --onefile --windowed --name VITA-Engine desktop/vita_engine_app.py
```

GitHub Actions also builds `VITA-Engine.exe` automatically for the `feat/vita-ai-windows-client` branch.

## Product / Price Catalog Contract

Technical product identity is separated from commercial pricing. Panel and inverter selection is **brand → model → technical specification**. Prices are maintained independently so a procurement-cost update does not require engineering-code changes.

The existing Windows Excel price-update workflow remains the compatibility contract. Product codes can be used in the `Anahtar` column; for example:

- `INV-HUA-100-001` → Huawei SUN2000-100KTL → 100 kW
- `PAN-ACS-620-001` → ACS Energy 620W Mono → 620 W

The current VITA procurement-cost example is **4,000 USD** for `INV-HUA-100-001`. This is a procurement cost, not a customer selling price. The selling price is calculated separately from overhead and margin rules.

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
- [x] Local-first cognitive Windows client prototype
- [ ] AI-supported product selection
- [ ] Full project optimization
- [ ] Digital Twin
- [ ] MITOS research/simulation execution
- [ ] Distributed Knowledge Network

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
