import copy
import unittest

from core.validation.repair_advisor import propose_engineering_repairs


class TestRepairAdvisor(unittest.TestCase):
    def test_mismatch_returns_multiple_unapplied_options(self):
        source = {
            "capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 100000,
        }
        original = copy.deepcopy(source)
        result = propose_engineering_repairs(source)
        self.assertEqual(result["workflow_status"], "awaiting_human_review")
        self.assertTrue(result["human_approval_required"])
        self.assertFalse(result["auto_repair_enabled"])
        self.assertFalse(result["source_result_modified"])
        self.assertEqual(source, original)
        proposal = next(p for p in result["proposals"] if p["issue_code"] == "PRODUCTION_MISMATCH")
        self.assertGreaterEqual(len(proposal["options"]), 2)
        self.assertEqual(proposal["selection_status"], "awaiting_human_approval")
        self.assertIsNone(proposal["approved_action"])
        self.assertFalse(proposal["applied"])
        self.assertTrue(all("verification" in option for option in proposal["options"]))

    def test_valid_result_does_not_create_repair_proposals(self):
        result = propose_engineering_repairs({
            "capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 150000,
        })
        self.assertEqual(result["proposal_count"], 0)
        self.assertEqual(result["workflow_status"], "no_repair_needed")
        self.assertFalse(result["human_approval_required"])

    def test_unknown_issue_has_safe_escalation_path(self):
        # The public advisor always validates the supplied result; an upstream error
        # provides a deterministic issue with a registered safe escalation path.
        result = propose_engineering_repairs({"error": "unclassified upstream failure"})
        proposal = result["proposals"][0]
        self.assertEqual(proposal["issue_code"], "UPSTREAM_ERROR")
        self.assertEqual(proposal["options"][0]["action"], "resolve_upstream_error")
        self.assertFalse(proposal["applied"])


if __name__ == "__main__":
    unittest.main()
