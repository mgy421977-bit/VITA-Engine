"""Regression tests for the transparent GES calculator."""
import math
import unittest

from energy.ges_calculator import calculate_ges


class TestGESCalculator(unittest.TestCase):
    def test_production_uses_explicit_capacity_and_specific_yield(self):
        result = calculate_ges(
            100, location="İzmir", specific_yield_kwh_per_kwp_year=1500
        )
        self.assertEqual(result["annual_kwh"], 150000)
        self.assertEqual(result["specific_yield_kwh_per_kwp_year"], 1500)
        self.assertIsNone(result["simple_payback_years"])
        self.assertIn("caller_supplied", result["assumptions"]["specific_yield_source"])
        self.assertTrue(result["validation"]["valid"])
        self.assertEqual(result["diagnostics"]["diagnosis_count"], 0)

    def test_default_yield_is_disclosed_as_placeholder(self):
        result = calculate_ges(100)
        self.assertEqual(result["annual_kwh"], 140000)
        self.assertTrue(any("generic placeholder" in item for item in result["warnings"]))
        self.assertIsNone(result["roi_years"])

    def test_simple_payback_only_when_both_financial_inputs_are_given(self):
        result = calculate_ges(100, capex_try=2_000_000, annual_savings_try=400_000)
        self.assertEqual(result["simple_payback_years"], 5.0)
        self.assertEqual(result["roi_years"], 5.0)

    def test_financial_inputs_must_be_paired(self):
        with self.assertRaisesRegex(ValueError, "must be supplied together"):
            calculate_ges(100, capex_try=2_000_000)

    def test_capacity_must_be_finite_and_positive(self):
        for value in (0, -1, math.inf, -math.inf, math.nan, "invalid"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate_ges(value)

    def test_yield_must_be_finite_and_positive(self):
        for value in (0, -1, math.inf, math.nan):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate_ges(100, specific_yield_kwh_per_kwp_year=value)

    def test_zero_savings_is_rejected_instead_of_dividing_by_zero(self):
        with self.assertRaisesRegex(ValueError, "annual_savings_try"):
            calculate_ges(100, capex_try=2_000_000, annual_savings_try=0)

    def test_boolean_values_are_not_numeric_capacity_or_yield(self):
        for value in (True, False):
            with self.subTest(value=value), self.assertRaises(ValueError):
                calculate_ges(value)
            with self.subTest(yield_value=value), self.assertRaises(ValueError):
                calculate_ges(100, specific_yield_kwh_per_kwp_year=value)

    def test_location_must_not_be_blank(self):
        with self.assertRaisesRegex(ValueError, "location"):
            calculate_ges(100, location="  ")


if __name__ == "__main__":
    unittest.main()
