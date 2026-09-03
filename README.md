# VITA Engine

**Vitavolt Intelligent Technical Assistant Engine**

An integrated engineering platform for renewable energy, water management, sustainability, carbon reduction, and technical feasibility studies.

## Slogan

**Engineering Intelligence for Sustainable Infrastructure**

## Amaç

VITA Engine is a modular digital engineering platform developed by Vitavolt Global to automate technical calculations, feasibility studies, product selection, cost estimation, sustainability analysis, and proposal generation for renewable energy, water management, and industrial infrastructure projects.

## Ürün Mimarisi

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
│   ├── Rainwater Harvesting
│   ├── Grey Water
│   ├── Wastewater
│   └── Water Efficiency
├── VITA Carbon
│   ├── Carbon Footprint
│   ├── ESG
│   ├── CBAM
│   └── Net Zero
├── VITA Home
│   ├── Smart Home
│   ├── Solar Home
│   ├── Battery
│   └── Energy Management
├── VITA Industry
│   ├── EPC
│   ├── Energy Audit
│   ├── Process Optimization
│   └── Technical Consulting
├── VITA Quote Engine
├── VITA Database Engine
├── VITA Report Engine
└── VITA AI (gelecek sürüm)
```

## Yol Haritası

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
- Google Maps entegrasyonu
- PVGIS güneş verisi
- Çatı analizi
- ROI ve finans modülü
- CRM entegrasyonu

### VITA Engine v3.0
- Yapay zekâ destekli ürün seçimi
- Otomatik proje optimizasyonu
- Dijital ikiz (Digital Twin)
- VITA AI Assistant

## Katkıda Bulunma

Vitavolt ekibi ve geliştiriciler için geliştirilmektedir.

## Lisans

© 2026 Vitavolt Global Enerji İnşaat Taahüt Ltd. Şti.

---

**🚀 VITA Engine ile sürdürülebilir geleceği tasarlayalım!**


## TEP ve Emisyon Uyum Motoru

`compliance/` paketi firma ve tesis enerji tüketimlerini TEP'e dönüştürür, enerji yöneticisi eşiklerini açıklar, TR ETS için ön kapsam taraması yapar ve eksiklerden bir yol haritası üretir.

```python
from compliance import AssessmentService, CompanyProfile, EnergyConsumption, RoadmapService

company = CompanyProfile(
    company_id="C-001",
    name="Örnek Fabrika",
    facility_type="industrial",
    energy=(
        EnergyConsumption("electricity", 11_630_000, "kWh", "2025", data_quality="invoiced"),
    ),
    emissions_capacity_tco2e=12_500,
)

report = AssessmentService().assess(company, "2025")
actions = RoadmapService().generate(report.rule_results)
print(report.total_tep)
print(actions)
```

Elektrik için teknik TEP dönüşümü `3,6 MJ/kWh ÷ 41.868 MJ/TEP` temeline dayanır. Doğal gaz ve diğer yakıtlar için kaynak/dönem doğrulaması yapılmış katsayı veya alt ısıl değer sağlanmadan sonuç üretilmez. Bu tasarım, eksik veya varsayımsal verinin sessizce kanuni sonuç gibi kullanılmasını engeller.

Emisyon faktörleri yıl ve bağlantı noktası bazında tutulur. Katalogda bulunmayan bir yıl için sistem otomatik olarak başka bir yılın faktörünü kullanmaz; açık hata döndürür. TR ETS kapsamı, faaliyet ekleri ve geçiş hükümleri uzman doğrulaması gerektirdiğinden otomatik sonuç `NEEDS_EXPERT_REVIEW` veya `UNKNOWN` olarak işaretlenebilir.

Ayrıntılı EXE ve masaüstü dağıtım mimarisi için `docs/EXE-masaustu-mimari.md`; TEP, emisyon ve mevzuat tasarımı için `docs/TEP-uyum-sistem-tasarimi.md` dosyalarına bakınız.
