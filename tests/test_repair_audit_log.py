import sqlite3
import tempfile
import unittest
from pathlib import Path

from core.validation.repair_audit_log import RepairAuditLog
from core.validation.repair_workflow_service import AuditedRepairWorkflow


class TestRepairAuditLog(unittest.TestCase):
    def test_events_persist_and_hash_chain_verifies_after_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "audit.sqlite3"
            log = RepairAuditLog(path)
            log.append_event(
                workflow_id="wf-1", event_type="review_prepared", actor="system",
                metadata={"proposal_count": 1}, payload={"input": 42},
            )
            log.append_event(
                workflow_id="wf-1", event_type="action_approved", actor="reviewer",
                metadata={"action": "inspect"}, payload={"approved": True},
            )
            reopened = RepairAuditLog(path)
            self.assertEqual(len(reopened.list_events("wf-1")), 2)
            self.assertTrue(reopened.verify_chain()["valid"])
            self.assertEqual(reopened.verify_chain()["checked_events"], 2)

    def test_memory_database_is_supported(self):
        log = RepairAuditLog(":memory:")
        log.append_event(workflow_id="wf-memory", event_type="test", actor="system")
        self.assertEqual(len(log.list_events()), 1)
        self.assertTrue(log.verify_chain()["valid"])

    def test_rows_cannot_be_updated_or_deleted_through_normal_sql(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "audit.sqlite3"
            log = RepairAuditLog(path)
            log.append_event(workflow_id="wf-append-only", event_type="test", actor="system")
            with sqlite3.connect(path) as connection:
                with self.assertRaises(sqlite3.IntegrityError):
                    connection.execute("UPDATE repair_audit_events SET actor = 'changed'")
                with self.assertRaises(sqlite3.IntegrityError):
                    connection.execute("DELETE FROM repair_audit_events")

    def test_payload_is_hashed_not_stored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "audit.sqlite3"
            log = RepairAuditLog(path)
            log.append_event(
                workflow_id="wf-2", event_type="test", actor="system",
                payload={"private_input": "do-not-store"},
            )
            stored = sqlite3.connect(path).execute(
                "SELECT metadata_json, payload_sha256 FROM repair_audit_events"
            ).fetchone()
            self.assertNotIn("do-not-store", stored[0])
            self.assertIsNotNone(stored[1])

    def test_chain_detects_modified_event(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "audit.sqlite3"
            log = RepairAuditLog(path)
            log.append_event(workflow_id="wf-3", event_type="one", actor="system")
            with sqlite3.connect(path) as connection:
                connection.execute("DROP TRIGGER repair_audit_no_update")
                connection.execute(
                    "UPDATE repair_audit_events SET actor = ? WHERE sequence = 1",
                    ("tampered",),
                )
            result = log.verify_chain()
            self.assertFalse(result["valid"])
            self.assertEqual(result["reason"], "event_hash_mismatch")

    def test_audited_workflow_records_prepare_approval_and_revalidation(self):
        with tempfile.TemporaryDirectory() as folder:
            log = RepairAuditLog(Path(folder) / "audit.sqlite3")
            workflow = AuditedRepairWorkflow(log, workflow_id="wf-integrated")
            original = {
                "capacity_kw": 100,
                "specific_yield_kwh_per_kwp_year": 1500,
                "annual_kwh": 100000,
            }
            packet = workflow.prepare(original)
            approved = workflow.approve(
                packet,
                issue_code="PRODUCTION_MISMATCH",
                action="reconcile_capacity_yield_units",
                reviewer="reviewer",
                rationale="Check against source documents.",
            )
            result = workflow.revalidate(
                approved,
                {"capacity_kw": 100, "specific_yield_kwh_per_kwp_year": 1500, "annual_kwh": 150000},
                reviewer="reviewer",
                change_summary="Recomputed from verified inputs.",
            )
            self.assertTrue(result["candidate_accepted"])
            events = log.list_events("wf-integrated")
            self.assertEqual(
                [event["event_type"] for event in events],
                ["review_prepared", "action_approved", "candidate_revalidated"],
            )
            self.assertTrue(log.verify_chain()["valid"])
            self.assertFalse(events[-1]["metadata"]["engineering_signoff_complete"])


if __name__ == "__main__":
    unittest.main()
