from vita_quick_feasibility_app import render_page


def test_local_demo_discloses_preliminary_status_and_human_review():
    page = render_page()
    assert "VITA Quick Feasibility 1.0" in page
    assert "ön değerlendirmedir" in page
    assert "Mühendis onayı gerekir" in page
    assert 'name="self_consumption_kwh"' in page
    assert 'name="co2_factor_kg_per_kwh"' in page


def test_local_demo_escapes_result_content():
    page = render_page(result={"label": "<script>alert(1)</script>"})
    assert "<script>" not in page
    assert "&lt;script&gt;" in page
