import unittest

from core.validation.engineering_checks import validate_engineering_result


class TestEngineeringChecks(unittest.TestCase):
    def test_consistent_production_and_payback_pass(self):
        result = validate_engineering_result({
            "pv_capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 150000,
            "capex_try": 2_000_000,
            "annual_savings_try": 400_000,
            "simple_payback_years": 5,
        })
        self.assertTrue(result["valid"])
        self.assertEqual(result["issue_count"], 0)
        self.assertFalse(result["auto_corrected"])

    def test_production_mismatch_is_flagged(self):
        result = validate_engineering_result({
            "capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 100000,
        })
        self.assertFalse(result["valid"])
        self.assertIn("PRODUCTION_MISMATCH", [x["code"] for x in result["issues"]])

    def test_zero_capacity_is_flagged(self):
        result = validate_engineering_result({
            "pv_capacity_kw": 0,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 0,
        })
        self.assertFalse(result["valid"])
        self.assertIn("INVALID_CAPACITY", [x["code"] for x in result["issues"]])

    def test_payback_mismatch_is_flagged(self):
        result = validate_engineering_result({
            "capex_try": 2_000_000,
            "annual_savings_try": 400_000,
            "simple_payback_years": 2,
        })
        self.assertIn("PAYBACK_MISMATCH", [x["code"] for x in result["issues"]])

    def test_non_finite_and_negative_values_are_flagged(self):
        result = validate_engineering_result({"capacity_kw": -1, "annual_kwh": float("inf")})
        codes = [x["code"] for x in result["issues"]]
        self.assertIn("NEGATIVE_CAPACITY", codes)
        self.assertIn("NON_FINITE_FIELD", codes)

    def test_boolean_values_are_not_accepted_as_numeric_inputs(self):
        result = validate_engineering_result({"capacity_kw": True})
        self.assertFalse(result["valid"])
        self.assertIn("NON_NUMERIC_FIELD", [x["code"] for x in result["issues"]])
        with self.assertRaises(ValueError):
            validate_engineering_result({}, relative_tolerance=True)

    def test_invalid_tolerance_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_engineering_result({}, relative_tolerance=2)


if __name__ == "__main__":
    unittest.main()
