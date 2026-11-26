from reports.quick_feasibility_report import render_quick_feasibility_report


def sample_result():
    return {
        "status": "PRELIMINARY_ESTIMATE",
        "location": "İzmir",
        "panel_code": "PANEL-01",
        "inverter_code": "INV-01",
        "capacity_kw": 10.0,
        "inverter_power_kw": 10.0,
        "num_panels": 20,
        "annual_kwh": 14500,
        "specific_yield_kwh_per_kwp_year": 1450,
        "annual_consumption_kwh": 12000,
        "maximum_possible_overlap_kwh": 12000,
        "self_consumption_kwh": None,
        "investment_try": None,
        "annual_savings_try": None,
        "co2_tons_saved": None,
        "roi": None,
        "bom": {"panels": 20, "inverter": 1, "mc4_pairs_estimate": 20,
                "dc_cable_m_estimate": 550, "notes": "Yaklaşık BOM"},
        "warnings": ["Saha incelemesi gereklidir."],
    }


def test_report_labels_preliminary_status_and_engineering_scope():
    report = render_quick_feasibility_report(sample_result())
    assert "Çatı GES Ön Fizibilite Raporu" in report
    assert "MÜHENDİSLİK ONAYI GEREKİR" in report
    assert "saatlik öz tüketim çakışmasını kanıtlamaz" in report
    assert "Saha incelemesi gereklidir." in report
    assert "Yazdır / PDF olarak kaydet" in report


def test_report_escapes_untrusted_values():
    result = sample_result()
    result["location"] = "<script>alert(1)</script>"
    report = render_quick_feasibility_report(result)
    assert "<script>" not in report
    assert "&lt;script&gt;" in report


def test_report_marks_missing_financial_and_carbon_inputs():
    report = render_quick_feasibility_report(sample_result())
    assert report.count("Hesaplanmadı / veri sağlanmadı") >= 3
