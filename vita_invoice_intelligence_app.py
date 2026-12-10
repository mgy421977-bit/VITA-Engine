"""Loopback-only VITA Invoice Intelligence prototype (no public hosting)."""
from __future__ import annotations

import argparse
from datetime import date
from email import policy
from email.parser import BytesParser
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import parse_qs

from energy.solar.solar_engine import SolarEngine
from anne_export import build_anne_payload
from reports.quick_feasibility_report import render_quick_feasibility_report
from vita_invoice_intelligence import MAX_XML_BYTES, apply_period_override, parse_ubl_invoice

MAX_REQUEST_BYTES = MAX_XML_BYTES + 64 * 1024
DEFAULT_PANEL = "PAN-CW-M12-132TNBR-TOPCON"
DEFAULT_INVERTER = "INV-HUA-100-M2"


def _parse_form(content_type: str, body: bytes) -> dict:
    if content_type.startswith("multipart/form-data"):
        message = BytesParser(policy=policy.default).parsebytes(
            b"Content-Type: " + content_type.encode("ascii") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
        )
        fields = {}
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if not name:
                continue
            payload = part.get_payload(decode=True) or b""
            if part.get_filename():
                fields[name] = {"filename": part.get_filename(), "content": payload}
            else:
                charset = part.get_content_charset() or "utf-8"
                fields[name] = payload.decode(charset, errors="replace")
        return fields
    if content_type.startswith("application/x-www-form-urlencoded"):
        parsed = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        return {key: values[-1] for key, values in parsed.items()}
    raise ValueError("Desteklenmeyen form içerik türü.")


def _number(fields: dict, key: str, label: str, optional: bool = False):
    raw = str(fields.get(key, "")).strip()
    if not raw:
        if optional:
            return None
        raise ValueError(f"{label} zorunludur.")
    try:
        value = float(raw.replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"{label} sayısal olmalıdır.") from exc
    if value <= 0 or value != value or value == float("inf"):
        raise ValueError(f"{label} sıfırdan büyük ve sonlu olmalıdır.")
    return value


def _manual_evidence(fields: dict) -> dict:
    kwh = _number(fields, "manual_kwh", "Dönem tüketimi (kWh)")
    amount = _number(fields, "manual_amount", "Fatura tutarı", optional=True)
    start = str(fields.get("period_start", "")).strip()
    end = str(fields.get("period_end", "")).strip()
    if not start or not end:
        raise ValueError("Manuel girişte günlük ortalama için dönem başlangıç ve bitiş tarihleri gereklidir.")
    # Reuse the same date and period validation as XML evidence.
    evidence = {
        "document_type": "MANUAL_ENTRY", "invoice_id": None, "issue_date": None,
        "invoice_type": None, "customer_name": "Manuel veri girişi",
        "period_start": start, "period_end": end, "period_days": None,
        "consumption_kwh": kwh, "payable_amount": amount, "currency": "TRY" if amount is not None else None,
        "reactive_candidates": [], "line_evidence": [], "warnings": [
            "Bu bölüm e-Fatura okuması değildir; kullanıcı tarafından girilen veridir.",
            "Fatura tutarı toplam maliyettir; enerji birim tarifesi olarak yorumlanmamıştır.",
            "Reaktif kalem elle girilmediği için reaktif uygunluk sonucu verilmez.",
        ], "source": "MANUAL", "status": "USER_SUPPLIED",
    }
    return apply_period_override(evidence, start, end)


def _build_result(fields: dict) -> dict:
    upload = fields.get("invoice_xml")
    if isinstance(upload, dict) and upload.get("content"):
        filename = str(upload.get("filename", "")).lower()
        if not filename.endswith(".xml"):
            raise ValueError("Lütfen .xml uzantılı UBL e-Fatura dosyası seçin.")
        evidence = parse_ubl_invoice(upload["content"])
        evidence = apply_period_override(
            evidence, str(fields.get("period_start", "")).strip() or None,
            str(fields.get("period_end", "")).strip() or None,
        )
    else:
        evidence = _manual_evidence(fields)

    roof_area = _number(fields, "roof_area_m2", "Kullanılabilir çatı alanı", optional=True)
    location = str(fields.get("location", "İzmir")).strip() or "Belirtilmedi"
    panel_code = str(fields.get("panel_code", DEFAULT_PANEL)).strip() or DEFAULT_PANEL
    inverter_code = str(fields.get("inverter_code", DEFAULT_INVERTER)).strip() or DEFAULT_INVERTER
    yield_rate = _number(fields, "specific_yield", "Özgül üretim varsayımı", optional=True) or 1450.0

    solar = None
    anne_payload = None
    if roof_area is not None and evidence.get("consumption_kwh") and evidence.get("period_days"):
        daily_kwh = evidence["consumption_kwh"] / evidence["period_days"]
        solar = SolarEngine().calculate_ges(
            location=location, roof_area_m2=roof_area, daily_consumption_kwh=daily_kwh,
            panel_code=panel_code, inverter_code=inverter_code,
            specific_yield_kwh_per_kwp_year=yield_rate,
        )
        anne_payload = build_anne_payload(
            invoice=evidence,
            solar_result=solar,
            input_snapshot={
                "location": location,
                "roof_area_m2": roof_area,
                "daily_consumption_kwh": daily_kwh,
                "period_days": evidence["period_days"],
                "consumption_kwh": evidence["consumption_kwh"],
                "panel_code": panel_code,
                "inverter_code": inverter_code,
                "specific_yield_kwh_per_kwp_year": yield_rate,
                "panel_area_m2": 2.6,
            },
        )
    elif roof_area is None:
        evidence["warnings"].append("GES ön hesabı için kullanılabilir çatı alanı girilmedi.")
    elif not evidence.get("period_days"):
        evidence["warnings"].append("Dönem doğrulanmadığı için GES yıllık tüketim girdisi oluşturulmadı.")
    elif not evidence.get("consumption_kwh"):
        evidence["warnings"].append("Doğrulanmış tüketim bulunmadığı için GES ön hesabı çalıştırılmadı.")

    return {"invoice": evidence, "solar": solar, "anne_payload": anne_payload}


def _render_result(result: dict) -> str:
    invoice = result["invoice"]
    solar = result.get("solar")
    anne_payload = result.get("anne_payload")
    def show(value):
        if value is None:
            return "Doğrulanamadı / veri yok"
        if isinstance(value, float):
            return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return escape(str(value))
    rows = [
        ("Müşteri", invoice.get("customer_name")),
        ("Fatura no", invoice.get("invoice_id")),
        ("Fatura tarihi", invoice.get("issue_date")),
        ("Dönem", f'{invoice.get("period_start") or "?"} – {invoice.get("period_end") or "?"}'),
        ("Dönem süresi", f'{show(invoice.get("period_days"))} gün'),
        ("Doğrulanmış aktif tüketim", f'{show(invoice.get("consumption_kwh"))} kWh'),
        ("Ödenecek tutar", f'{show(invoice.get("payable_amount"))} {invoice.get("currency") or ""}'),
        ("Reaktif inceleme adayı", f'{len(invoice.get("reactive_candidates", []))} satır'),
    ]
    table = "".join(f"<tr><th>{escape(label)}</th><td>{show(value)}</td></tr>" for label, value in rows)
    reactive = "".join(
        f'<li>{escape(item["description"])} — {show(item["amount"])} {escape(item.get("currency") or "")}. '
        "Reaktif kalem adayıdır; kesin arıza/ceza teşhisi değildir.</li>"
        for item in invoice.get("reactive_candidates", [])
    ) or "<li>Reaktif satır tespit edilmedi. Bu durum kompanzasyon uygunluğunu kanıtlamaz.</li>"
    warnings = "".join(f"<li>{escape(warning)}</li>" for warning in invoice.get("warnings", []))
    line_rows = "".join(
        f'<tr><td>{item["line"]}</td><td>{escape(item.get("description") or "—")}</td>'
        f'<td>{show(item.get("quantity"))} {escape(item.get("unit") or "")}</td>'
        f'<td>{show(item.get("normalized_kwh"))}</td></tr>'
        for item in invoice.get("line_evidence", [])
    )
    solar_html = render_quick_feasibility_report(solar) if solar else (
        '<div class="notice">GES ön hesabı için doğrulanmış tüketim dönemi ve kullanılabilir çatı alanı gereklidir.</div>'
    )
    return f"""
    <section class="panel">
      <h2>Fatura röntgeni</h2><p class="muted">Durum: {escape(invoice.get("status", "UNKNOWN"))} · Kaynak: {escape(invoice.get("source", "UNKNOWN"))}</p>
      <table>{table}</table>
      <h3>Reaktif satır incelemesi</h3><ul>{reactive}</ul>
      <h3>Veri uyarıları</h3><ul>{warnings or "<li>Ek uyarı yok.</li>"}</ul>
      <details><summary>Okunan fatura satırları ve kaynak değerler</summary>
        <table><tr><th>Satır</th><th>Açıklama</th><th>Miktar</th><th>Normalize kWh</th></tr>{line_rows}</table>
      </details>
      <h2>GES ön fizibilitesi</h2>{solar_html}
      {'<p><a href="/anne-contract.json" download>ANNE değerlendirmesi için veri paketini indir ↓</a></p>' if anne_payload else ""}
      <p class="notice"><b>Ürün sınırı:</b> Bu prototip kesin tasarım, tasarruf, amortisman, BESS boyutlandırması, teşvik uygunluğu veya ürün bazlı SKDM avantajı üretmez. Bu başlıklar için ek veri ve uzman incelemesi gerekir.</p>
    </section>"""


def render_page(result: dict | None = None, error: str | None = None) -> str:
    output = _render_result(result) if result else ""
    if error:
        output = f'<p class="error">{escape(error)}</p>'
    today = date.today().isoformat()
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>VITA Invoice Intelligence</title>
    <style>
    :root{{--bg:#0b0f17;--panel:#111827;--line:#263244;--text:#f1f5f9;--muted:#9aa8ba;--cyan:#38bdf8;--green:#34d399}}
    *{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px system-ui;line-height:1.55}}
    main{{max-width:980px;margin:36px auto;padding:0 20px}}h1{{font-size:clamp(25px,4vw,36px);line-height:1.15;margin:6px 0 12px}}
    h2{{font-size:21px;margin:24px 0 10px}}h3{{font-size:16px;margin:18px 0 8px}}p{{color:var(--muted)}}
    .eyebrow{{font-size:11px;letter-spacing:1.5px;color:var(--cyan);font-weight:800}}.panel{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px;margin-top:22px}}
    form{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}}label{{display:flex;flex-direction:column;gap:6px;color:#cbd5e1;font-size:13px}}
    input{{width:100%;padding:11px;border:1px solid #3a485c;border-radius:8px;background:#0b0f17;color:white;font:inherit}}
    input[type=file]{{padding:8px}}button{{grid-column:1/-1;background:var(--green);color:#052e24;padding:13px;border:0;border-radius:9px;font-weight:800;font-size:15px;cursor:pointer}}
    .muted{{color:var(--muted)}}.notice{{background:#172333;border-left:3px solid var(--cyan);padding:13px 15px;border-radius:8px;color:#d4deea}}
    .error{{background:#3a1720;color:#fecdd3;padding:13px;border-radius:8px}}table{{width:100%;border-collapse:collapse;margin:12px 0}}td,th{{text-align:left;padding:10px;border-bottom:1px solid var(--line);vertical-align:top}}th{{color:#9aa8ba;width:40%}}
    details{{margin:15px 0}}summary{{cursor:pointer;color:var(--cyan)}}.report{{background:#fff;color:#18212b;border-radius:12px;padding:22px;margin-top:18px}}.report p,.report li{{color:#38485a}}.report table th,.report table td{{border-bottom:1px solid #dce2e7;color:#18212b}}.report-head{{border-bottom:2px solid #173b56;padding-bottom:12px}}.report-head strong{{display:block;color:#8a4b00}}.report button{{background:#173b56;color:white}}
    @media(max-width:600px){{main{{padding:0 12px}}.panel{{padding:15px}}}}
    </style></head><body><main>
      <div class="eyebrow">VITAVOLT GLOBAL · VITA INTELLIGENCE</div>
      <h1>Enerjiden Karara: E-Fatura Röntgeni</h1>
      <p>UBL e-Fatura verisini okuyun, doğrulanmış tüketimi çıkarın ve mevcut VITA SolarEngine ile kontrollü GES ön değerlendirmesi alın.</p>
      <div class="notice"><b>Gizlilik:</b> Bu prototip yalnızca bu bilgisayarda 127.0.0.1 üzerinde çalışır. XML, VITA uygulama sunucusuna veya internete gönderilmez. Dosya boyutu en fazla 2 MB. Bu güvence, uygulamanın çalıştığı bilgisayardaki diğer yazılımları kapsamaz.</div>
      <section class="panel"><h2>Fatura ve tesis bilgileri</h2>
      <form method="post" enctype="multipart/form-data">
        <label>e-Fatura XML dosyası (tercihli)<input type="file" name="invoice_xml" accept=".xml,application/xml,text/xml"></label>
        <label>Manuel dönem tüketimi (kWh) — XML yoksa<input name="manual_kwh" type="number" step="any" min="0"></label>
        <label>Manuel fatura tutarı (TL) — isteğe bağlı<input name="manual_amount" type="number" step="any" min="0"></label>
        <label>Dönem başlangıcı — XML'de yoksa<input name="period_start" type="date" value=""></label>
        <label>Dönem bitişi — XML'de yoksa<input name="period_end" type="date" value=""></label>
        <label>Kullanılabilir çatı alanı (m²)<input name="roof_area_m2" type="number" step="any" min="0"></label>
        <label>Tesis konumu<input name="location" value="İzmir"></label>
        <label>Panel ürün kodu<input name="panel_code" value="{DEFAULT_PANEL}"></label>
        <label>İnverter ürün kodu<input name="inverter_code" value="{DEFAULT_INVERTER}"></label>
        <label>Özgül üretim varsayımı (kWh/kWp-yıl)<input name="specific_yield" type="number" step="any" min="1" value="1450"></label>
        <button type="submit">Faturayı analiz et ve ön raporu oluştur →</button>
      </form></section>
      {output}
      <p class="muted">VITA Invoice Intelligence · Prototip · Yerel kullanım · Kesin mühendislik projesi değildir.</p>
    </main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    latest_anne_payload: dict | None = None

    def _send(self, status: int, page: str):
        body = page.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/anne-contract.json":
            payload = type(self).latest_anne_payload
            if payload is None:
                self.send_error(404, "Henüz ANNE veri paketi oluşturulmadı.")
                return
            body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="vita-anne-contract.json"')
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self._send(200, render_page())

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_REQUEST_BYTES:
                raise ValueError("İstek boş veya izin verilen boyuttan büyük.")
            fields = _parse_form(self.headers.get("Content-Type", ""), self.rfile.read(length))
            result = _build_result(fields)
            type(self).latest_anne_payload = result.get("anne_payload")
            self._send(200, render_page(result=result))
        except (ValueError, UnicodeError, KeyError) as exc:
            self._send(400, render_page(error=str(exc)))

    def log_message(self, fmt, *args):
        # Do not log request bodies, filenames, customer data, or invoice values.
        print("VITA Invoice Intelligence: request handled")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run local VITA Invoice Intelligence prototype.")
    parser.add_argument("--host", default="127.0.0.1", choices=["127.0.0.1", "localhost"])
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"VITA Invoice Intelligence: http://{args.host}:{args.port} — Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nVITA Invoice Intelligence stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
