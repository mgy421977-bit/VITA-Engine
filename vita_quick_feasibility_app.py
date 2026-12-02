"""Local-only browser demo for VITA Quick Feasibility (127.0.0.1)."""
from __future__ import annotations
import argparse
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from energy.solar.solar_engine import SolarEngine
from reports.quick_feasibility_report import render_quick_feasibility_report

FIELDS = [
    ("location", "Konum", "İzmir", "text"),
    ("roof_area_m2", "Kullanılabilir çatı alanı (m²)", "200", "number"),
    ("daily_consumption_kwh", "Günlük tüketim (kWh)", "150", "number"),
    ("panel_code", "Panel ürün kodu", "PAN-CW-M12-132TNBR-TOPCON", "text"),
    ("inverter_code", "İnverter ürün kodu", "INV-HUA-100-M2", "text"),
    ("specific_yield_kwh_per_kwp_year", "Özgül üretim varsayımı (kWh/kWp-yıl)", "1450", "number"),
    ("panel_area_m2", "Panel alanı varsayımı (m²)", "2.6", "number"),
    ("capex_try_per_kw", "Yatırım maliyeti (TL/kW) — isteğe bağlı", "", "number"),
    ("electricity_price_try_per_kwh", "Elektrik birim fiyatı (TL/kWh) — isteğe bağlı", "", "number"),
    ("self_consumption_kwh", "Yıllık öz tüketim (kWh) — profil/uzman girdisi", "", "number"),
    ("co2_factor_kg_per_kwh", "Emisyon faktörü (kgCO₂/kWh) — doğrulanmış kaynak", "", "number"),
]

def render_page(result=None, error=None):
    controls = []
    for name, label, default, kind in FIELDS:
        controls.append(f'<label>{html.escape(label)}<input name="{name}" type="{kind}" step="any" value="{html.escape(default)}"></label>')
    result_html = ""
    if result is not None:
        result_html = render_quick_feasibility_report(result) + '<details><summary>Ham hesaplama verisi (JSON)</summary><pre>' + html.escape(json.dumps(result, ensure_ascii=False, indent=2)) + "</pre></details>"
    if error:
        result_html = '<p class="error">' + html.escape(error) + "</p>"
    return """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>VITA Quick Feasibility</title><style>
    body{font:16px system-ui;max-width:920px;margin:32px auto;padding:0 18px;color:#18212b;background:#f5f7f8}
    h1{margin-bottom:4px} .muted{color:#536273} form{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;background:white;padding:22px;border-radius:14px}
    label{display:flex;flex-direction:column;gap:6px;font-size:14px}input{padding:10px;border:1px solid #bdc7d1;border-radius:8px;font:inherit}
    button{grid-column:1/-1;padding:13px;border:0;border-radius:8px;background:#173b56;color:white;font-weight:700;font-size:16px}
    pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#fff;padding:18px;border-radius:12px}.report{background:white;margin-top:22px;padding:26px;border-radius:14px}.report table{width:100%;border-collapse:collapse;margin:10px 0 22px}.report th,.report td{text-align:left;padding:9px;border-bottom:1px solid #dce2e7}.report th{width:42%}.report-head{border-bottom:2px solid #173b56;padding-bottom:14px}.report-head p,.report-foot{color:#536273}.report-head strong{display:block;color:#8a4b00;margin:10px 0}.report-head small{display:block;margin-top:10px;color:#536273}.report button{padding:12px 18px;border:0;border-radius:8px;background:#173b56;color:white;font-weight:700}@media print{body{max-width:none;margin:0;background:white}.report{margin:0;padding:0}.report button,form,.notice{display:none!important}details{display:none!important}h2,h3{break-after:avoid}table{break-inside:avoid}}.error{color:#a11;background:#fee;padding:12px;border-radius:8px}
    .notice{background:#fff7df;padding:14px;border-radius:10px;margin:18px 0}</style><body>
    <h1>VITA Quick Feasibility 1.0</h1><p class="muted">Çatı GES ön fizibilite prototipi</p>
    <div class="notice"><b>Önemli:</b> Sonuçlar ön değerlendirmedir. Üretim varsayımsaldır; BOM yaklaşık değerdir. Saatlik çakışma girdisi olmadan tasarruf/geri ödeme, doğrulanmış emisyon faktörü olmadan CO₂ hesaplanmaz. Mühendis onayı gerekir.</div>
    <form method="post">""" + "".join(controls) + """<button type="submit">Ön değerlendirmeyi hesapla</button></form>""" + result_html + "</body></html>"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = render_page().encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > 16000:
            self.send_error(413); return
        data = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
        def val(key): return data.get(key, [""])[0].strip()
        def optional_number(key): return float(val(key)) if val(key) else None
        try:
            result = SolarEngine().calculate_ges(
                location=val("location"), roof_area_m2=float(val("roof_area_m2")),
                daily_consumption_kwh=float(val("daily_consumption_kwh")),
                panel_code=val("panel_code"), inverter_code=val("inverter_code"),
                specific_yield_kwh_per_kwp_year=float(val("specific_yield_kwh_per_kwp_year")),
                panel_area_m2=float(val("panel_area_m2")),
                capex_try_per_kw=optional_number("capex_try_per_kw"),
                electricity_price_try_per_kwh=optional_number("electricity_price_try_per_kwh"),
                self_consumption_kwh=optional_number("self_consumption_kwh"),
                co2_factor_kg_per_kwh=optional_number("co2_factor_kg_per_kwh"),
            )
            page = render_page(result=result)
        except (ValueError, TypeError) as exc:
            page = render_page(error=str(exc))
        body = page.encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, fmt, *args):
        print("VITA local demo:", fmt % args)

def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the local VITA Quick Feasibility browser demo.")
    parser.add_argument("--host", default="127.0.0.1", choices=["127.0.0.1", "localhost"], help="Loopback only; external binding is disabled.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535: parser.error("port must be between 1024 and 65535")
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"VITA Quick Feasibility is available at http://{args.host}:{args.port} — Ctrl+C to stop")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nVITA demo stopped.")
    finally: server.server_close()

if __name__ == "__main__": main()
