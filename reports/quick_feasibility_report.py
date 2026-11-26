"""Customer-facing, explicitly preliminary HTML report for Quick Feasibility."""
from __future__ import annotations

import html
from datetime import datetime, timezone


def _value(value):
    if value is None:
        return "Hesaplanmadı / veri sağlanmadı"
    if isinstance(value, float):
        return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return html.escape(str(value))


def render_quick_feasibility_report(result: dict) -> str:
    """Return a printable report fragment; never upgrades preliminary status."""
    bom = result.get("bom") or {}
    roi = result.get("roi") or {}
    rows = [
        ("Konum", result.get("location")),
        ("Panel ürün kodu", result.get("panel_code")),
        ("İnverter ürün kodu", result.get("inverter_code")),
        ("Kurulu DC güç", f"{_value(result.get('capacity_kw'))} kWp"),
        ("İnverter AC güç", f"{_value(result.get('inverter_power_kw'))} kW"),
        ("Panel adedi", result.get("num_panels")),
        ("Yıllık üretim ön tahmini", f"{_value(result.get('annual_kwh'))} kWh/yıl"),
        ("Özgül üretim varsayımı", f"{_value(result.get('specific_yield_kwh_per_kwp_year'))} kWh/kWp-yıl"),
        ("Yıllık tüketim", f"{_value(result.get('annual_consumption_kwh'))} kWh/yıl"),
        ("Mümkün azami enerji örtüşmesi", f"{_value(result.get('maximum_possible_overlap_kwh'))} kWh/yıl"),
        ("Girilen öz tüketim", f"{_value(result.get('self_consumption_kwh'))} kWh/yıl"),
        ("Yatırım tutarı", f"{_value(result.get('investment_try'))} TL"),
        ("Yıllık tasarruf", f"{_value(result.get('annual_savings_try'))} TL/yıl"),
        ("Basit geri ödeme", f"{_value(roi.get('payback_years'))} yıl"),
        ("CO₂ azaltımı", f"{_value(result.get('co2_tons_saved'))} ton/yıl"),
    ]
    table_rows = "".join(
        f"<tr><th>{html.escape(str(label))}</th><td>{value if isinstance(value, str) and value.startswith(('Hesaplanmadı',)) else _value(value)}</td></tr>"
        for label, value in rows
    )
    warning_items = "".join(f"<li>{html.escape(str(item))}</li>" for item in result.get("warnings", []))
    bom_rows = "".join(
        f"<tr><th>{html.escape(str(label))}</th><td>{_value(value)}</td></tr>"
        for label, value in [
            ("Panel", bom.get("panels")),
            ("İnverter", bom.get("inverter")),
            ("MC4 çift tahmini", bom.get("mc4_pairs_estimate")),
            ("DC kablo tahmini", f"{_value(bom.get('dc_cable_m_estimate'))} m"),
            ("BOM notu", bom.get("notes")),
        ]
    )
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""
<section class="report">
  <div class="report-head"><p>VITAVOLT GLOBAL · VITA ENGINE</p>
  <h2>Çatı GES Ön Fizibilite Raporu</h2>
  <strong>ÖN DEĞERLENDİRME — MÜHENDİSLİK ONAYI GEREKİR</strong>
  <small>Rapor zamanı: {generated}</small></div>
  <h3>1. Teknik değerlendirme</h3>
  <table>{table_rows}</table>
  <h3>2. Gösterge niteliğinde malzeme listesi (BOM)</h3>
  <table>{bom_rows}</table>
  <h3>3. Hesaplama uyarıları ve doğrulama gereksinimleri</h3>
  <ul>{warning_items}</ul>
  <h3>4. Kapsam ve sorumluluk sınırı</h3>
  <p>Bu rapor, kullanıcı tarafından girilen bilgiler ve katalog verileri üzerinden oluşturulmuş bir ön taramadır.
  Kesin teklif, uygulama projesi, finansman kararı veya performans garantisi değildir.
  Çatı taşıyıcılığı, statik uygunluk, gölgelenme, yön/eğim, yerleşim mesafeleri, elektrik altyapısı,
  string tasarımı, koruma elemanları, şebeke bağlantısı ve ilgili mevzuat yetkin mühendis tarafından
  saha verileriyle doğrulanmalıdır. Özgül üretim girdisi saha özelinde PVGIS/PVsyst veya eşdeğer yöntemle
  kontrol edilmelidir. Yıllık enerji toplamları saatlik öz tüketim çakışmasını kanıtlamaz.</p>
  <p class="report-foot">Durum: {html.escape(str(result.get("status", "PRELIMINARY_ESTIMATE")))} ·
  Otomatik rapor; teknik sorumlu incelemesi olmadan müşteriye kesin teklif olarak sunulamaz.</p>
  <button type="button" onclick="window.print()">Yazdır / PDF olarak kaydet</button>
</section>
"""
