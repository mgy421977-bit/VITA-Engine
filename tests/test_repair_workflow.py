import copy
import unittest

from core.validation.repair_workflow import (
    approve_repair_option,
    prepare_repair_review,
    revalidate_candidate,
)


class TestHumanApprovedRepairWorkflow(unittest.TestCase):
    def setUp(self):
        self.original = {
            "capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 100000,
        }
        self.packet = prepare_repair_review(self.original)

    def test_approval_records_human_choice_but_does_not_apply(self):
        before = copy.deepcopy(self.packet)
        approved = approve_repair_option(
            self.packet,
            issue_code="PRODUCTION_MISMATCH",
            action="reconcile_capacity_yield_units",
            reviewer="engineering-reviewer",
            rationale="Check capacity and yield units against approved source documents.",
        )
        self.assertEqual(self.packet, before)
        proposal = next(p for p in approved["proposals"] if p["issue_code"] == "PRODUCTION_MISMATCH")
        self.assertEqual(proposal["approved_action"], "reconcile_capacity_yield_units")
        self.assertEqual(proposal["selection_status"], "approved_for_human_execution")
        self.assertFalse(proposal["applied"])
        self.assertEqual(proposal["approval"]["reviewer"], "engineering-reviewer")

    def test_cannot_approve_action_not_offered(self):
        with self.assertRaises(ValueError):
            approve_repair_option(
                self.packet,
                issue_code="PRODUCTION_MISMATCH",
                action="silently_set_production_to_zero",
                reviewer="reviewer",
                rationale="Not an approved action.",
            )

    def test_candidate_requires_recorded_approval(self):
        with self.assertRaises(ValueError):
            revalidate_candidate(
                self.packet,
                {"capacity_kw": 100, "specific_yield_kwh_per_kwp_year": 1500, "annual_kwh": 150000},
                reviewer="reviewer",
                change_summary="Candidate corrected from verified source.",
            )

    def test_candidate_revalidated_without_mutating_original(self):
        approved = approve_repair_option(
            self.packet,
            issue_code="PRODUCTION_MISMATCH",
            action="reconcile_capacity_yield_units",
            reviewer="reviewer",
            rationale="Verify and reconcile the production inputs.",
        )
        original_before = copy.deepcopy(self.original)
        candidate = {
            "capacity_kw": 100,
            "specific_yield_kwh_per_kwp_year": 1500,
            "annual_kwh": 150000,
        }
        result = revalidate_candidate(
            approved,
            candidate,
            reviewer="reviewer",
            change_summary="Annual production recalculated from approved capacity and yield.",
        )
        self.assertTrue(result["candidate_accepted"])
        self.assertEqual(result["workflow_status"], "candidate_revalidated")
        self.assertFalse(result["candidate_matches_source"])
        self.assertEqual(len(result["candidate_result_sha256"]), 64)
        self.assertFalse(result["original_result_modified"])
        self.assertFalse(result["repair_executed_by_software"])
        self.assertFalse(result["engineering_signoff_complete"])
        self.assertEqual(self.original, original_before)
        self.assertEqual(candidate["annual_kwh"], 150000)

    def test_approval_is_bound_to_review_packet_and_source_digest(self):
        approved = approve_repair_option(
            self.packet,
            issue_code="PRODUCTION_MISMATCH",
            action="reconcile_capacity_yield_units",
            reviewer="reviewer",
            rationale="Verify the source calculation.",
        )
        proposal = next(p for p in approved["proposals"] if p["issue_code"] == "PRODUCTION_MISMATCH")
        self.assertEqual(proposal["approval"]["review_id"], approved["review_id"])
        self.assertEqual(proposal["approval"]["source_result_sha256"], approved["source_result_sha256"])
        self.assertEqual(len(approved["source_result_sha256"]), 64)

        tampered = copy.deepcopy(approved)
        tampered["review_id"] = "different-review"
        with self.assertRaises(ValueError):
            revalidate_candidate(
                tampered,
                {"capacity_kw": 100, "specific_yield_kwh_per_kwp_year": 1500, "annual_kwh": 150000},
                reviewer="reviewer",
                change_summary="Recomputed from verified inputs.",
            )

    def test_invalid_candidate_stays_blocked_for_review(self):
        approved = approve_repair_option(
            self.packet,
            issue_code="PRODUCTION_MISMATCH",
            action="reconcile_capacity_yield_units",
            reviewer="reviewer",
            rationale="Reconcile the units.",
        )
        result = revalidate_candidate(
            approved,
            {"capacity_kw": 100, "specific_yield_kwh_per_kwp_year": 1500, "annual_kwh": 1},
            reviewer="reviewer",
            change_summary="Candidate submitted for validation.",
        )
        self.assertFalse(result["candidate_accepted"])
        self.assertEqual(result["workflow_status"], "candidate_rejected_pending_review")

    def test_required_review_metadata_is_enforced(self):
        with self.assertRaises(ValueError):
            approve_repair_option(
                self.packet,
                issue_code="PRODUCTION_MISMATCH",
                action="reconcile_capacity_yield_units",
                reviewer=" ",
                rationale="A reason.",
            )


if __name__ == "__main__":
    unittest.main()
