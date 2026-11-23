import unittest

from core.validation.engineering_checks import validate_engineering_result
from core.validation.engineering_diagnostics import (
    analyze_engineering_result,
    diagnose_engineering_result,
)


class TestEngineeringDiagnostics(unittest.TestCase):
    def test_production_mismatch_gets_actionable_hint(self):
        validation = validate_engineering_result({
            "capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 100000,
        })
        result = diagnose_engineering_result(validation)
        self.assertEqual(result["diagnosis_count"], 1)
        diagnosis = result["diagnoses"][0]
        self.assertEqual(diagnosis["code"], "PRODUCTION_MISMATCH")
        self.assertIn("kW vs kWp", diagnosis["recommended_check"])
        self.assertFalse(result["root_cause_confirmed"])
        self.assertFalse(result["auto_corrected"])
        self.assertTrue(result["requires_engineering_review"])

    def test_multiple_issues_are_diagnosed_without_mutating_input(self):
        validation = validate_engineering_result({
            "pv_capacity_kw": 0,
            "specific_yield_kwh_per_kwp_year": -1,
            "annual_kwh": 0,
        })
        original_codes = [item["code"] for item in validation["issues"]]
        result = diagnose_engineering_result(validation)
        self.assertEqual(
            [item["code"] for item in result["diagnoses"]],
            original_codes,
        )
        self.assertEqual([item["code"] for item in validation["issues"]], original_codes)
        self.assertTrue(result["requires_engineering_review"])

    def test_unknown_code_is_reported_without_inventing_a_cause(self):
        result = diagnose_engineering_result({
            "issues": [{"code": "NEW_UNMAPPED_CODE", "field": "example"}]
        })
        self.assertEqual(result["diagnoses"][0]["code"], "NEW_UNMAPPED_CODE")
        self.assertIn("No rule-based explanation", result["diagnoses"][0]["likely_cause"])
        self.assertFalse(result["root_cause_confirmed"])

    def test_combined_analysis_validates_then_diagnoses(self):
        result = analyze_engineering_result({
            "capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 100000,
        })
        self.assertFalse(result["validation"]["valid"])
        self.assertEqual(
            result["validation"]["issues"][0]["code"],
            result["diagnostics"]["diagnoses"][0]["code"],
        )

    def test_invalid_input_shape_is_rejected(self):
        with self.assertRaises(ValueError):
            diagnose_engineering_result([])
        with self.assertRaises(ValueError):
            diagnose_engineering_result({"issues": "not-a-list"})


if __name__ == "__main__":
    unittest.main()
