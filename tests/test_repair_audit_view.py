import tempfile
import unittest
from pathlib import Path

from core.validation.repair_audit_log import RepairAuditLog
from core.validation.repair_audit_view import build_repair_audit_timeline


class TestRepairAuditView(unittest.TestCase):
    def test_builds_timeline_for_workflow_and_discloses_signoff_boundary(self):
        with tempfile.TemporaryDirectory() as folder:
            log = RepairAuditLog(Path(folder) / "audit.sqlite3")
            log.append_event(
                workflow_id="wf-view", event_type="review_prepared", actor="system",
                metadata={"proposal_count": 2},
            )
            log.append_event(
                workflow_id="wf-view", event_type="action_approved", actor="reviewer",
                metadata={"issue_code": "PRODUCTION_MISMATCH", "action": "reconcile_capacity_yield_units"},
            )
            summary = build_repair_audit_timeline(log, "wf-view")
            self.assertEqual(summary["event_count"], 2)
            self.assertEqual(summary["timeline"][0]["label"], "Engineering review prepared")
            self.assertTrue(summary["integrity"]["valid"])
            self.assertFalse(summary["engineering_signoff_complete"])
            self.assertIn("not tamper-proof", summary["note"])

    def test_rejects_blank_workflow_id(self):
        log = RepairAuditLog(":memory:")
        with self.assertRaises(ValueError):
            build_repair_audit_timeline(log, " ")


if __name__ == "__main__":
    unittest.main()
