"""Safe UBL invoice extraction for the VITA Invoice Intelligence prototype.

This module extracts evidence only. It does not infer a tariff, engineering fault,
investment return, BESS size, incentive eligibility, or product-level CBAM benefit.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import re
import xml.etree.ElementTree as ET

MAX_XML_BYTES = 2 * 1024 * 1024
CONSUMPTION_RE = re.compile(
    r"\baktif\s+enerji|\baktif\s+tüketim|\baktif\s+elektrik|"
    r"\belektrik\s+tüketim|\bgündüz\s+tüketim|\bpuant\s+tüketim|\bgece\s+tüketim",
    re.IGNORECASE,
)
REACTIVE_RE = re.compile(r"reaktif|endüktif|kapasitif", re.IGNORECASE)
KWH_UNITS = {"KWH", "KW.H", "KILOWATT-HOUR", "KILOWATT HOUR"}
MWH_UNITS = {"MWH", "MW.H", "MEGAWATT-HOUR", "MEGAWATT HOUR"}


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag.split(":")[-1]


def _children(element: ET.Element | None, name: str) -> list[ET.Element]:
    if element is None:
        return []
    return [child for child in list(element) if _local_name(child.tag) == name]


def _child(element: ET.Element | None, name: str) -> ET.Element | None:
    matches = _children(element, name)
    return matches[0] if matches else None


def _text(element: ET.Element | None) -> str | None:
    if element is None or element.text is None:
        return None
    value = element.text.strip()
    return value or None


def _path_text(element: ET.Element | None, *path: str) -> str | None:
    current = element
    for name in path:
        current = _child(current, name)
        if current is None:
            return None
    return _text(current)


def _decimal(value: str | None, field: str) -> Decimal | None:
    if value is None:
        return None
    try:
        number = Decimal(value.strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"UBL alanı sayısal değil: {field}") from exc
    if not number.is_finite():
        raise ValueError(f"UBL alanı sonlu bir sayı değil: {field}")
    return number


def _period_days(start: str | None, end: str | None) -> int | None:
    if not start or not end:
        return None
    try:
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
    except ValueError:
        return None
    if end_date < start_date:
        raise ValueError("Fatura dönem bitiş tarihi başlangıç tarihinden önce olamaz.")
    return (end_date - start_date).days + 1


def parse_ubl_invoice(xml_content: str | bytes) -> dict:
    """Parse a UBL Invoice and return normalized, source-oriented evidence.

    Only explicitly recognized kWh/MWh consumption lines contribute to kWh.
    Missing/unknown units are never silently interpreted as kWh.
    """
    if isinstance(xml_content, str):
        raw = xml_content.encode("utf-8")
    elif isinstance(xml_content, bytes):
        raw = xml_content
    else:
        raise TypeError("XML içeriği metin veya bytes olmalıdır.")
    if not raw or len(raw) > MAX_XML_BYTES:
        raise ValueError("XML dosyası boş veya izin verilen 2 MB sınırından büyük.")
    upper = raw.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("Güvenlik nedeniyle DOCTYPE/ENTITY içeren XML kabul edilmiyor.")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError("XML biçimi geçersiz veya bozuk.") from exc
    if _local_name(root.tag) != "Invoice":
        raise ValueError("Desteklenen belge türü UBL Invoice olmalıdır.")

    customer_party = _child(root, "AccountingCustomerParty")
    party = _child(customer_party, "Party")
    customer = (
        _path_text(party, "PartyName", "Name")
        or _path_text(party, "PartyLegalEntity", "RegistrationName")
    )
    invoice_id = _text(_child(root, "ID"))
    issue_date = _text(_child(root, "IssueDate"))
    invoice_type = _text(_child(root, "InvoiceTypeCode"))
    currency = _text(_child(root, "DocumentCurrencyCode"))

    period_node = _child(root, "InvoicePeriod")
    period_start = _text(_child(period_node, "StartDate"))
    period_end = _text(_child(period_node, "EndDate"))
    period_days = _period_days(period_start, period_end)

    monetary_total = _child(root, "LegalMonetaryTotal")
    payable_node = _child(monetary_total, "PayableAmount")
    payable_amount = _decimal(_text(payable_node), "LegalMonetaryTotal/PayableAmount")
    payable_currency = payable_node.attrib.get("currencyID") if payable_node is not None else None
    currency = payable_currency or currency

    total_kwh = Decimal("0")
    reactive_candidates = []
    line_evidence = []
    warnings = []
    invoice_lines = [node for node in root.iter() if _local_name(node.tag) == "InvoiceLine"]

    for index, line in enumerate(invoice_lines, start=1):
        item = _child(line, "Item")
        name = _path_text(item, "Name")
        if not name:
            name = next((_text(node) for node in line.iter()
                         if _local_name(node.tag) == "Name" and _text(node)), None)
        quantity_node = _child(line, "InvoicedQuantity")
        quantity = _decimal(_text(quantity_node), f"InvoiceLine[{index}]/InvoicedQuantity")
        unit = (quantity_node.attrib.get("unitCode", "").strip().upper()
                if quantity_node is not None else "")
        amount_node = _child(line, "LineExtensionAmount")
        line_amount = _decimal(_text(amount_node), f"InvoiceLine[{index}]/LineExtensionAmount")
        line_currency = amount_node.attrib.get("currencyID") if amount_node is not None else None
        normalized_kwh = None

        if name and REACTIVE_RE.search(name) and line_amount is not None and line_amount > 0:
            reactive_candidates.append({
                "line": index, "description": name,
                "amount": float(line_amount), "currency": line_currency or currency,
                "classification": "REACTIVE_LINE_REVIEW_REQUIRED",
            })

        if name and CONSUMPTION_RE.search(name) and quantity is not None and quantity > 0:
            if unit in KWH_UNITS:
                normalized_kwh = quantity
            elif unit in MWH_UNITS:
                normalized_kwh = quantity * Decimal("1000")
            else:
                warnings.append(
                    f"Fatura satırı {index}: tüketim açıklaması bulundu ancak birim "
                    f"({unit or 'belirtilmemiş'}) doğrulanamadı; kWh toplamına eklenmedi."
                )
            if normalized_kwh is not None:
                total_kwh += normalized_kwh

        line_evidence.append({
            "line": index, "description": name, "quantity": float(quantity) if quantity is not None else None,
            "unit": unit or None, "normalized_kwh": float(normalized_kwh) if normalized_kwh is not None else None,
            "line_amount": float(line_amount) if line_amount is not None else None,
            "currency": line_currency,
        })

    if total_kwh == 0:
        warnings.append("Doğrulanmış aktif enerji tüketimi bulunamadı; otomatik miktar yedeklemesi yapılmadı.")
    if period_days is None:
        warnings.append("Fatura dönemi doğrulanamadı; günlük/ yıllık tüketim türetilmedi.")
    if payable_amount is None:
        warnings.append("Ödenecek toplam tutar doğrulanamadı.")
    if not currency:
        warnings.append("Fatura para birimi doğrulanamadı.")

    return {
        "document_type": "UBL_INVOICE",
        "invoice_id": invoice_id,
        "issue_date": issue_date,
        "invoice_type": invoice_type,
        "customer_name": customer or "Müşteri unvanı okunamadı",
        "period_start": period_start,
        "period_end": period_end,
        "period_days": period_days,
        "consumption_kwh": float(total_kwh) if total_kwh > 0 else None,
        "payable_amount": float(payable_amount) if payable_amount is not None else None,
        "currency": currency,
        "reactive_candidates": reactive_candidates,
        "line_evidence": line_evidence,
        "warnings": warnings,
        "source": "XML",
        "status": "EXTRACTED_NEEDS_VALIDATION",
    }


def apply_period_override(evidence: dict, start: str | None, end: str | None) -> dict:
    """Apply user-entered period dates only when XML period is unavailable."""
    if evidence.get("period_days") is not None or not start or not end:
        return evidence
    days = _period_days(start, end)
    if days is None:
        raise ValueError("Elle girilen fatura dönemi tarihleri geçerli değil.")
    updated = dict(evidence)
    updated["period_start"] = start
    updated["period_end"] = end
    updated["period_days"] = days
    updated["period_source"] = "USER_SUPPLIED"
    updated["warnings"] = list(evidence.get("warnings", []))
    updated["warnings"] = [w for w in updated["warnings"] if "Fatura dönemi doğrulanamadı" not in w]
    updated["warnings"].append("Fatura dönemi kullanıcı tarafından girildi; orijinal XML dönem alanı değildi.")
    return updated
