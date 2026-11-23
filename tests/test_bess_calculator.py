import math
import unittest

from energy.bess_calculator import calculate_bess


class TestBESSCalculator(unittest.TestCase):
    def test_usable_energy_and_runtime(self):
        result = calculate_bess(100, 50, 20, depth_of_discharge=0.9, discharge_efficiency=0.95)
        self.assertEqual(result["usable_energy_kwh"], 85.5)
        self.assertEqual(result["ideal_runtime_hours"], 4.275)
        self.assertTrue(result["power_feasible"])

    def test_load_above_power_is_flagged(self):
        result = calculate_bess(100, 20, 25)
        self.assertFalse(result["power_feasible"])
        self.assertTrue(any("exceeds continuous BESS power" in w for w in result["warnings"]))

    def test_invalid_inputs_are_rejected(self):
        for kwargs in (
            {"nominal_energy_kwh": 0, "continuous_power_kw": 1, "load_power_kw": 1},
            {"nominal_energy_kwh": 10, "continuous_power_kw": -1, "load_power_kw": 1},
            {"nominal_energy_kwh": 10, "continuous_power_kw": 1, "load_power_kw": math.nan},
            {"nominal_energy_kwh": 10, "continuous_power_kw": 1, "load_power_kw": 1, "depth_of_discharge": 1.1},
            {"nominal_energy_kwh": 10, "continuous_power_kw": 1, "load_power_kw": 1, "discharge_efficiency": 0},
            {"nominal_energy_kwh": True, "continuous_power_kw": 1, "load_power_kw": 1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                calculate_bess(**kwargs)


if __name__ == "__main__":
    unittest.main()
