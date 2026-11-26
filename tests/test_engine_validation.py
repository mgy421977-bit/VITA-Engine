import math
import pytest
from core.utils.converter import calculate_roi, co2_savings, finite_number
from energy.ges_calculator import calculate_ges as simple_ges
from energy.solar.solar_engine import SolarEngine
@pytest.mark.parametrize("value", [-1,float("nan"),float("inf"),-float("inf"),True,"nope"])
def test_finite_number_rejects_invalid_nonnegative_inputs(value):
    with pytest.raises(ValueError): finite_number("value", value)
def test_roi_rejects_zero_capex_and_negative_savings():
    with pytest.raises(ValueError): calculate_roi(0,10)
    with pytest.raises(ValueError): calculate_roi(100,-1)
def test_roi_zero_savings_has_no_fabricated_payback():
    result=calculate_roi(100,0); assert result["payback_years"] is None; assert result["roi_percent"]==0; assert any("undefined" in w for w in result["warnings"])
def test_co2_requires_explicit_factor():
    with pytest.raises(TypeError): co2_savings(1000)
    with pytest.raises(ValueError): co2_savings(float("nan"),0.4)
def test_simple_ges_does_not_return_hardcoded_payback():
    result=simple_ges(100,"İzmir"); assert result["annual_kwh"]==140000; assert result["roi_years"] is None; assert result["warnings"]
@pytest.mark.parametrize("value",[0,-1,math.nan,math.inf])
def test_simple_ges_rejects_invalid_capacity(value):
    with pytest.raises(ValueError): simple_ges(value)
def test_solar_engine_omits_unprovided_finance():
    r=SolarEngine().calculate_ges("İzmir",100,20); assert r["investment_try"] is None; assert r["annual_savings_try"] is None; assert r["roi"] is None; assert r["co2_tons_saved"] is None; assert r["self_consumption_kwh"] is None; assert r["requires_engineering_review"]
def test_solar_engine_does_not_infer_savings_from_annual_totals():
    r=SolarEngine().calculate_ges("İzmir",100,20,capex_try_per_kw=30000,electricity_price_try_per_kwh=4); assert r["investment_try"]>0; assert r["annual_savings_try"] is None; assert r["roi"] is None
def test_solar_engine_finance_requires_explicit_overlap():
    r=SolarEngine().calculate_ges("İzmir",100,20,capex_try_per_kw=30000,electricity_price_try_per_kwh=4,self_consumption_kwh=5000,co2_factor_kg_per_kwh=0.42); assert r["annual_savings_try"]==20000; assert r["roi"]["payback_years"] is not None; assert r["co2_tons_saved"]>0
def test_solar_engine_rejects_overlap_above_physical_bound():
    with pytest.raises(ValueError,match="cannot exceed"): SolarEngine().calculate_ges("İzmir",100,20,self_consumption_kwh=10**9)
@pytest.mark.parametrize("roof,consumption",[(0,10),(-1,10),(10,-1),(math.inf,1)])
def test_solar_engine_rejects_invalid_site_inputs(roof,consumption):
    with pytest.raises(ValueError): SolarEngine().calculate_ges("İzmir",roof,consumption)
def test_solar_engine_rejects_unknown_product_codes():
    with pytest.raises(ValueError,match="Product not found"): SolarEngine().calculate_ges("İzmir",100,20,"NOT-A-PANEL","NOT-AN-INVERTER")
