import math
import pytest

from water.rainwater.rainwater_engine import RainwaterEngine
from water.greywater.greywater_engine import GreywaterEngine
from water.wastewater.wastewater_engine import WastewaterEngine


@pytest.mark.parametrize("area", [0, -1, math.nan, math.inf])
def test_rainwater_rejects_invalid_roof_area(area):
    with pytest.raises(ValueError):
        RainwaterEngine().calculate(roof_area=area)


def test_rainwater_discloses_fallback_assumptions():
    result = RainwaterEngine().calculate(city="UnknownCity", roof_type="UnknownRoof")
    assert result["status"] == "PRELIMINARY_ESTIMATE"
    assert len(result["warnings"]) == 2


@pytest.mark.parametrize("people,litres", [(-1, 150), (1, -1), (math.nan, 10), (1, math.inf)])
def test_greywater_rejects_invalid_inputs(people, litres):
    with pytest.raises(ValueError):
        GreywaterEngine().calculate(personnel=people, daily_consumption_l=litres)


def test_greywater_zero_use_does_not_fabricate_payback():
    result = GreywaterEngine().calculate(personnel=0, daily_consumption_l=150)
    assert result["roi"]["payback_years"] is None
    assert result["warnings"]


@pytest.mark.parametrize("flow", [-1, math.nan, math.inf])
def test_wastewater_rejects_invalid_flow(flow):
    with pytest.raises(ValueError):
        WastewaterEngine().calculate(flow_m3_day=flow)
