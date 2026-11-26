import unittest

from compliance import CompanyProfile, EnergyConsumption
from compliance.sustainability_core import (
    CarbonAssessmentService,
    TaxonomyScreeningEngine,
    SustainabilityCoreService,
)


class CarbonCoreTests(unittest.TestCase):
    def test_distribution_electricity_uses_exact_year_factor(self):
        item = EnergyConsumption("electricity", 1000, "kWh", "2025", data_quality="invoiced")
        report = CarbonAssessmentService().assess([item], 2025)
        self.assertAlmostEqual(report.total_tco2e, 0.469, places=6)
        self.assertEqual(report.status, "PRELIMINARY_ESTIMATE")
        self.assertEqual(report.lines[0].scope, "Scope 2")
        self.assertTrue(report.calculation_id.startswith("CARBON-"))

    def test_missing_factor_year_fails_closed(self):
        item = EnergyConsumption("electricity", 1000, "kWh", "2026")
        with self.assertRaisesRegex(ValueError, "faktörü katalogda yok"):
            CarbonAssessmentService().assess([item], 2026)

    def test_estimated_data_is_disclosed(self):
        item = EnergyConsumption("electricity", 1000, "kWh", "2025", data_quality="estimated")
        report = CarbonAssessmentService().assess([item], 2025)
        self.assertTrue(any("estimated" in warning for warning in report.warnings))


class TaxonomyCoreTests(unittest.TestCase):
    def setUp(self):
        self.engine = TaxonomyScreeningEngine()
        self.states = {
            "ACTIVITY_ELIGIBILITY": "YES",
            "SUBSTANTIAL_CONTRIBUTION": "YES",
            "DNSH": "YES",
            "MINIMUM_SAFEGUARDS": "YES",
            "TECHNICAL_SCREENING": "YES",
        }
        self.evidence = {key: ("DOC-001",) for key in self.states}

    def test_unknowns_produce_insufficient_data(self):
        result = self.engine.assess(
            "EU_TAXONOMY", "review-required-2026-10", "4.1", "Electricity generation",
            {"ACTIVITY_ELIGIBILITY": "YES"},
            {"ACTIVITY_ELIGIBILITY": ("DOC-1",)},
        )
        self.assertEqual(result.status, "INSUFFICIENT_DATA")
        self.assertIn("DNSH", result.missing_evidence)

    def test_no_criterion_fails_screening(self):
        states = dict(self.states)
        states["DNSH"] = "NO"
        result = self.engine.assess(
            "EU_TAXONOMY", "review-required-2026-10", "4.1", "Electricity generation",
            states, self.evidence,
        )
        self.assertEqual(result.status, "SCREENING_NOT_ALIGNED")

    def test_all_checks_with_evidence_still_requires_expert_verification(self):
        result = self.engine.assess(
            "TR_GREEN_TAXONOMY", "review-required-2026-10", "RENEWABLE-ENERGY",
            "Renewable electricity generation", self.states, self.evidence,
        )
        self.assertEqual(result.status, "POTENTIALLY_ALIGNED_REQUIRES_EXPERT_VERIFICATION")
        self.assertNotEqual(result.framework, "EU_TAXONOMY")

    def test_framework_and_version_are_mandatory(self):
        with self.assertRaises(ValueError):
            self.engine.assess("EU_TAXONOMY", "", "4.1", "Activity", {}, {})

    def test_unknown_criterion_rejected(self):
        with self.assertRaisesRegex(ValueError, "Bilinmeyen kriter"):
            self.engine.assess(
                "EU_TAXONOMY", "v1", "4.1", "Activity", {"MADE_UP": "YES"}
            )


class OrchestrationTests(unittest.TestCase):
    def test_ets_assessment_returns_unknown_when_capacity_missing(self):
        company = CompanyProfile("C1", "Test Co", "industrial", energy=(
            EnergyConsumption("electricity", 1000, "kWh", "2025"),
        ))
        result = SustainabilityCoreService().assess_ets(company, 2025)
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertIn("source_url", result)


if __name__ == "__main__":
    unittest.main()
