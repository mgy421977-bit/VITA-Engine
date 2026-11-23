import math
import unittest
from unittest.mock import patch

from core.utils.converter import calculate_roi, co2_savings, kw_to_mw, m2_to_ha
from energy.ges_calculator import calculate_ges
from energy.solar.solar_engine import SolarEngine


class TestConverterHelpers(unittest.TestCase):
    def test_unit_conversions(self):
        self.assertEqual(kw_to_mw(1000), 1)
        self.assertEqual(m2_to_ha(10000), 1)

    def test_co2_factor_is_explicitly_configurable(self):
        self.assertEqual(co2_savings(1000, 0.4), 0.4)

    def test_co2_factor_is_required(self):
        with self.assertRaises(TypeError):
            co2_savings(1000)

    def test_roi_requires_positive_inputs(self):
        self.assertEqual(calculate_roi(1000, 200)["payback_years"], 5)
        for args in ((0, 200), (1000, 0), (-1, 200), (1000, math.inf)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                calculate_roi(*args)

    def test_invalid_units_rejected(self):
        with self.assertRaises(ValueError):
            kw_to_mw(-1)
        for value in (True, False):
            with self.subTest(value=value), self.assertRaises(ValueError):
                kw_to_mw(value)


class TestSolarEngine(unittest.TestCase):
    @patch("energy.solar.solar_engine.get_inverter", return_value={"power_kw": 100})
    @patch("energy.solar.solar_engine.get_panel", return_value={"power_w": 500})
    @patch("energy.solar.solar_engine.log_info")
    def test_estimate_discloses_yield_and_does_not_invent_roi(self, _log, _panel, _inverter):
        result = SolarEngine().calculate_ges(
            "İzmir", 200, 150, usable_roof_fraction=0.8,
            specific_yield_kwh_per_kwp_year=1500
        )
        self.assertEqual(result["num_panels"], 61)
        self.assertEqual(result["annual_kwh"], 45750)
        self.assertIsNone(result["roi"])
        self.assertIsNone(result["co2_tons_saved"])
        self.assertTrue(result["warnings"])
        self.assertTrue(result["validation"]["valid"])
        self.assertEqual(result["diagnostics"]["diagnosis_count"], 0)
        self.assertFalse(result["diagnostics"]["root_cause_confirmed"])

    @patch("energy.solar.solar_engine.get_inverter", return_value={"power_kw": 100})
    @patch("energy.solar.solar_engine.get_panel", return_value={"power_w": 500})
    def test_insufficient_roof_area_is_flagged_by_validation(self, _panel, _inverter):
        result = SolarEngine().calculate_ges("İzmir", 1, 10)
        self.assertEqual(result["capacity_kw"], 0.0)
        self.assertFalse(result["validation"]["valid"])
        self.assertIn(
            "INVALID_CAPACITY",
            [issue["code"] for issue in result["validation"]["issues"]],
        )
        self.assertEqual(
            result["diagnostics"]["diagnoses"][0]["code"],
            "INVALID_CAPACITY",
        )
        self.assertTrue(result["diagnostics"]["requires_engineering_review"])

    @patch("energy.solar.solar_engine.get_inverter", return_value={"power_kw": 100})
    @patch("energy.solar.solar_engine.get_panel", return_value={"power_w": 500})
    def test_finance_requires_both_inputs(self, _panel, _inverter):
        with self.assertRaisesRegex(ValueError, "supplied together"):
            SolarEngine().calculate_ges("İzmir", 200, 150, capex_try=1_000_000)

    def test_rejects_invalid_roof_area(self):
        with self.assertRaises(ValueError):
            SolarEngine().calculate_ges("İzmir", 0, 150)
        with self.assertRaises(ValueError):
            SolarEngine().calculate_ges("İzmir", True, 150)


class TestGESCalculator(unittest.TestCase):
    def test_specific_yield_is_applied(self):
        result = calculate_ges(100, "İzmir", 1500)
        self.assertEqual(result["annual_kwh"], 150000)
        self.assertIsNone(result["simple_payback_years"])

    def test_no_hardcoded_payback(self):
        result = calculate_ges(100)
        self.assertIsNone(result["roi_years"])

    def test_rejects_invalid_capacity(self):
        for value in (0, -1, math.nan, math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                calculate_ges(value)


if __name__ == "__main__":
    unittest.main()
