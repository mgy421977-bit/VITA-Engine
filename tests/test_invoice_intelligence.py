import pytest

from vita_invoice_intelligence_app import _build_result, _parse_form, render_page
from vita_invoice_intelligence import apply_period_override, parse_ubl_invoice


SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
 xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2">
 <cbc:ID>TEST-2026-001</cbc:ID><cbc:IssueDate>2026-11-30</cbc:IssueDate>
 <cbc:DocumentCurrencyCode>TRY</cbc:DocumentCurrencyCode>
 <cac:AccountingCustomerParty><cac:Party><cac:PartyLegalEntity>
  <cbc:RegistrationName>ÖRNEK SANAYİ A.Ş.</cbc:RegistrationName>
 </cac:PartyLegalEntity></cac:Party></cac:AccountingCustomerParty>
 <cac:InvoicePeriod><cbc:StartDate>2026-11-01</cbc:StartDate><cbc:EndDate>2026-11-30</cbc:EndDate></cac:InvoicePeriod>
 <cac:LegalMonetaryTotal><cbc:PayableAmount currencyID="TRY">348500.00</cbc:PayableAmount></cac:LegalMonetaryTotal>
 <cac:InvoiceLine><cbc:InvoicedQuantity unitCode="KWH">68400</cbc:InvoicedQuantity>
  <cbc:LineExtensionAmount currencyID="TRY">273600.00</cbc:LineExtensionAmount>
  <cac:Item><cbc:Name>Aktif Enerji Tüketim Bedeli</cbc:Name></cac:Item></cac:InvoiceLine>
 <cac:InvoiceLine><cbc:InvoicedQuantity unitCode="MWH">1.25</cbc:InvoicedQuantity>
  <cbc:LineExtensionAmount currencyID="TRY">5000</cbc:LineExtensionAmount>
  <cac:Item><cbc:Name>Aktif Enerji Gündüz Tüketim</cbc:Name></cac:Item></cac:InvoiceLine>
 <cac:InvoiceLine><cbc:InvoicedQuantity unitCode="KWH">1</cbc:InvoicedQuantity>
  <cbc:LineExtensionAmount currencyID="TRY">18450.00</cbc:LineExtensionAmount>
  <cac:Item><cbc:Name>Endüktif Reaktif Enerji Bedeli</cbc:Name></cac:Item></cac:InvoiceLine>
</Invoice>""".encode("utf-8")


def test_parses_ubl_customer_period_currency_and_consumption_units():
    result = parse_ubl_invoice(SAMPLE)
    assert result["customer_name"] == "ÖRNEK SANAYİ A.Ş."
    assert result["invoice_id"] == "TEST-2026-001"
    assert result["period_days"] == 30
    assert result["consumption_kwh"] == 69650
    assert result["payable_amount"] == 348500
    assert result["currency"] == "TRY"


def test_reactive_line_is_review_candidate_not_confirmed_fault():
    result = parse_ubl_invoice(SAMPLE)
    assert len(result["reactive_candidates"]) == 1
    assert result["reactive_candidates"][0]["amount"] == 18450
    assert result["reactive_candidates"][0]["classification"] == "REACTIVE_LINE_REVIEW_REQUIRED"


def test_unknown_or_missing_unit_is_not_assumed_to_be_kwh():
    xml = SAMPLE.replace(b'unitCode="KWH">68400', b'unitCode="">68400')
    result = parse_ubl_invoice(xml)
    assert result["consumption_kwh"] == 1250
    assert any("birim" in warning for warning in result["warnings"])


def test_does_not_fallback_to_largest_quantity():
    xml = SAMPLE.replace("Aktif Enerji Tüketim Bedeli".encode("utf-8"), b"Genel Hizmet Bedeli")
    result = parse_ubl_invoice(xml)
    assert result["consumption_kwh"] == 1250
    assert result["consumption_kwh"] != 68400


def test_missing_period_does_not_create_annualizable_period():
    xml = SAMPLE.replace(
        b"<cac:InvoicePeriod><cbc:StartDate>2026-11-01</cbc:StartDate><cbc:EndDate>2026-11-30</cbc:EndDate></cac:InvoicePeriod>",
        b"",
    )
    result = parse_ubl_invoice(xml)
    assert result["period_days"] is None
    assert any("dönemi doğrulanamadı" in warning for warning in result["warnings"])


def test_invalid_xml_and_non_invoice_are_rejected():
    with pytest.raises(ValueError, match="bozuk"):
        parse_ubl_invoice(b"<Invoice>")
    with pytest.raises(ValueError, match="UBL Invoice"):
        parse_ubl_invoice(b"<CreditNote/>")


def test_doctype_and_entity_are_rejected():
    xml = b'<!DOCTYPE Invoice [<!ENTITY x "boom">]><Invoice>&x;</Invoice>'
    with pytest.raises(ValueError, match="DOCTYPE/ENTITY"):
        parse_ubl_invoice(xml)


def test_oversized_xml_is_rejected():
    with pytest.raises(ValueError, match="2 MB"):
        parse_ubl_invoice(b" " * (2 * 1024 * 1024 + 1))


def test_user_period_override_only_fills_missing_xml_period():
    result = parse_ubl_invoice(SAMPLE.replace(b"<cac:InvoicePeriod><cbc:StartDate>2026-11-01</cbc:StartDate><cbc:EndDate>2026-11-30</cbc:EndDate></cac:InvoicePeriod>", b""))
    updated = apply_period_override(result, "2026-11-01", "2026-11-30")
    assert updated["period_days"] == 30
    assert updated["period_source"] == "USER_SUPPLIED"
    original = parse_ubl_invoice(SAMPLE)
    unchanged = apply_period_override(original, "2026-10-01", "2026-10-31")
    assert unchanged["period_start"] == "2026-11-01"


def test_invalid_period_order_is_rejected():
    with pytest.raises(ValueError, match="önce olamaz"):
        apply_period_override(parse_ubl_invoice(SAMPLE.replace(b"<cac:InvoicePeriod><cbc:StartDate>2026-11-01</cbc:StartDate><cbc:EndDate>2026-11-30</cbc:EndDate></cac:InvoicePeriod>", b"")), "2026-12-01", "2026-11-01")



def test_local_app_integrates_existing_solar_engine_without_inventing_finance():
    result = _build_result({
        "manual_kwh": "30000",
        "manual_amount": "120000",
        "period_start": "2026-11-01",
        "period_end": "2026-11-30",
        "roof_area_m2": "2000",
        "location": "İzmir",
        "panel_code": "PAN-CW-M12-132TNBR-TOPCON",
        "inverter_code": "INV-HUA-100-M2",
        "specific_yield": "1450",
    })
    assert result["solar"]["status"] == "PRELIMINARY_ESTIMATE"
    assert result["solar"]["capacity_kw"] > 0
    assert result["solar"]["investment_try"] is None
    assert result["solar"]["annual_savings_try"] is None
    assert result["solar"]["roi"] is None
    assert result["solar"]["co2_tons_saved"] is None


def test_result_page_escapes_invoice_values_and_shows_scope_limits():
    evidence = parse_ubl_invoice(SAMPLE)
    evidence["customer_name"] = "<script>alert(1)</script>"
    page = render_page({"invoice": evidence, "solar": None})
    assert "<script>" not in page
    assert "&lt;script&gt;" in page
    assert "BESS boyutlandırması" in page


def test_multipart_upload_form_extracts_file_and_text_fields():
    boundary = "----vita-invoice-test"
    body = (
        f"--{boundary}\r\n".encode()
        + b'Content-Disposition: form-data; name="manual_kwh"\r\n\r\n'
        + b"12000\r\n"
        + f"--{boundary}\r\n".encode()
        + b'Content-Disposition: form-data; name="invoice_xml"; filename="bill.xml"\r\n'
        + b"Content-Type: application/xml\r\n\r\n"
        + b"<Invoice/>\r\n"
        + f"--{boundary}--\r\n".encode()
    )
    fields = _parse_form(f"multipart/form-data; boundary={boundary}", body)
    assert fields["manual_kwh"] == "12000"
    assert fields["invoice_xml"]["filename"] == "bill.xml"
    assert fields["invoice_xml"]["content"] == b"<Invoice/>"
