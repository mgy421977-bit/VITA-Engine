import unittest

from compliance import AssessmentService, CompanyProfile, EnergyConsumption, RoadmapService, TepEngine


class TepEngineTests(unittest.TestCase):
    def test_electricity_kwh_to_tep(self):
        item = EnergyConsumption("electricity", 11630, "kWh", "2025")
        result = TepEngine().calculate(item)
        self.assertAlmostEqual(result.tep, 1.0, places=5)
        self.assertEqual(result.factor_version, "engineering-2026-01")

    def test_unknown_fuel_requires_lhv(self):
        item = EnergyConsumption("natural_gas", 100, "Sm3", "2025")
        with self.assertRaises(ValueError):
            TepEngine().calculate(item)

    def test_negative_non_finite_and_boolean_consumption_rejected(self):
        for value in (-1, float("nan"), float("inf"), float("-inf"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                EnergyConsumption("electricity", value, "kWh", "2025")

    def test_invalid_lower_heating_value_rejected(self):
        for value in (0, -1, float("nan"), float("inf"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                EnergyConsumption("natural_gas", 100, "Sm3", "2025", lower_heating_value_mj_per_unit=value)

    def test_invalid_company_numeric_values_rejected(self):
        with self.assertRaises(ValueError):
            CompanyProfile("C-4", "Invalid", "industrial", installed_power_mw=float("nan"))
        with self.assertRaises(ValueError):
            CompanyProfile("C-5", "Invalid", "industrial", active_business_count=True)


class ComplianceTests(unittest.TestCase):
    def test_industrial_1000_tep_threshold(self):
        company = CompanyProfile(
            "C-1", "Örnek Fabrika", "industrial",
            energy=(EnergyConsumption("electricity", 11_630_000, "kWh", "2025"),),
        )
        report = AssessmentService().assess(company, "2025")
        energy_rule = report.rule_results[0]
        self.assertEqual(round(report.total_tep), 1000)
        self.assertEqual(energy_rule.status, "NEEDS_EXPERT_REVIEW")
        self.assertIn("tek başına tüketim verisi ihlal kanıtı değildir", energy_rule.reason)

    def test_missing_emission_capacity_is_unknown(self):
        company = CompanyProfile(
            "C-2", "Eksik Veri Ltd.", "industrial",
            energy=(EnergyConsumption("electricity", 1000, "kWh", "2025"),),
        )
        report = AssessmentService().assess(company, "2025")
        self.assertEqual(report.rule_results[-1].status, "UNKNOWN")
        self.assertTrue(report.has_unknowns)

    def test_roadmap_prioritizes_unknown_as_p0(self):
        company = CompanyProfile(
            "C-3", "Belirsiz Firma", "industrial",
            energy=(EnergyConsumption("electricity", 1000, "kWh", "2025"),),
        )
        report = AssessmentService().assess(company, "2025")
        actions = RoadmapService().generate(report.rule_results)
        self.assertTrue(any(action.priority == "P0" for action in actions))


if __name__ == "__main__":
    unittest.main()
