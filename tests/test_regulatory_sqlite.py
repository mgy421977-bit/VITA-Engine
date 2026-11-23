import os
import sqlite3
import tempfile
import unittest
from dataclasses import replace

from regulatory.catalog import REGULATION, iron_steel_rules
from regulatory.models import ScopeDecision, ScopeAssessment
from regulatory.services import CNProductScopeService, EUImporterObligationService, RegulatoryIsolationError
from regulatory.sqlite_repository import SQLiteRegulatoryRepository


class SQLiteRegulatoryRepositoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, 'regulatory.sqlite3')
        self.repo = SQLiteRegulatoryRepository(self.path)
        for rule in iron_steel_rules('tenant-a'):
            self.repo.add_scope_rule(rule)
        self.scope = CNProductScopeService(self.repo)
        self.imp = EUImporterObligationService(self.repo)

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def _assessment(self, tenant='tenant-a', code='7301'):
        return CNProductScopeService(self.repo).assess(tenant, code, '2026-01-01', REGULATION)

    def test_records_survive_close_and_reopen(self):
        assessment = self._assessment()
        self.repo.save_importer('tenant-a', __import__('regulatory.models', fromlist=['ImporterIdentity']).ImporterIdentity('imp', 'Importer', 'DE'))
        self.repo.close()
        reopened = SQLiteRegulatoryRepository(self.path)
        self.assertEqual(reopened.get_scope_assessment('tenant-a', assessment.assessment_id), assessment)
        self.assertIsNotNone(reopened.get_importer('tenant-a', 'imp'))
        self.assertTrue(reopened.connection.execute('SELECT 1 FROM ruleset_locks WHERE tenant_id=?', ('tenant-a',)).fetchone())
        reopened.close()
        self.repo = SQLiteRegulatoryRepository(self.path)

    def test_locked_ruleset_survives_restart_and_rejects_new_rule(self):
        self._assessment()
        self.repo.close()
        self.repo = SQLiteRegulatoryRepository(self.path)
        with self.assertRaises(ValueError):
            self.repo.add_scope_rule(iron_steel_rules('tenant-a')[0])
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("UPDATE regulatory_rules SET description='tampered' WHERE tenant_id='tenant-a'")

    def test_old_assessment_keeps_catalog_hash_and_can_be_revalidated(self):
        assessment = self._assessment()
        stored = self.repo.get_scope_assessment('tenant-a', assessment.assessment_id)
        self.assertEqual(stored.catalog_hash, assessment.catalog_hash)
        self.assertEqual(stored.assessment_fingerprint, assessment.assessment_fingerprint)
        self.assertEqual(self.repo.catalog_hash('tenant-a', REGULATION), stored.catalog_hash)

    def test_assessment_is_append_only_and_forged_save_rolls_back(self):
        assessment = self._assessment()
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("UPDATE scope_assessments SET reason='tampered' WHERE assessment_id=?", (assessment.assessment_id,))
        forged = ScopeAssessment('tenant-a', '7301', '2026-01-01', REGULATION, ScopeDecision.EXCLUDED, assessment.matched_rule_ids)
        with self.assertRaises(ValueError):
            self.repo.save_scope_assessment(forged)
        self.assertEqual(self.repo.connection.execute('SELECT COUNT(*) FROM scope_assessments').fetchone()[0], 1)

    def test_duplicate_transaction_does_not_duplicate_mass_or_audit(self):
        from regulatory.models import ImporterIdentity, ImportTransaction
        assessment = self._assessment()
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        item = ImportTransaction('tx', 'imp', 2026, '7301', 60, 'tonne', assessment.decision, 'iron_and_steel', scope_assessment=assessment)
        self.repo.add_import('tenant-a', item)
        with self.assertRaises(ValueError):
            self.repo.add_import('tenant-a', item)
        self.assertEqual(len(self.repo.list_imports('tenant-a', 'imp', 2026, REGULATION)), 1)
        self.assertEqual(self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_audit WHERE event_type='IMPORT_TRANSACTION_CREATED'").fetchone()[0], 1)
        self.assertEqual(self.imp.assess('tenant-a', 'imp', 2026, REGULATION).cumulative_mass, 60)

    def test_tenant_isolation_for_rules_assessments_importers_and_transactions(self):
        from regulatory.models import ImporterIdentity, ImportTransaction
        self.assertEqual(self.repo.list_scope_rules('tenant-b', REGULATION), [])
        assessment = self._assessment()
        self.assertIsNone(self.repo.get_scope_assessment('tenant-b', assessment.assessment_id))
        self.assertIsNone(self.repo.get_importer('tenant-b', 'imp'))
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        item = ImportTransaction('tx', 'imp', 2026, '7301', 1, 'tonne', assessment.decision, 'iron_and_steel', scope_assessment=assessment)
        with self.assertRaises(RegulatoryIsolationError):
            self.repo.add_import('tenant-b', item)
        self.assertEqual(self.repo.list_imports('tenant-b', 'imp', 2026), [])

    def test_audit_chain_verifies_and_detects_tampering(self):
        self._assessment()
        self.assertTrue(self.repo.verify_audit_chain('tenant-a'))
        self.repo.connection.execute('DROP TRIGGER regulatory_audit_no_update')
        self.repo.connection.execute("UPDATE regulatory_audit SET event_payload='{}' WHERE tenant_id='tenant-a'")
        self.assertFalse(self.repo.verify_audit_chain('tenant-a'))

    def test_audit_update_and_delete_are_blocked(self):
        self._assessment()
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("UPDATE regulatory_audit SET event_type='TAMPERED' WHERE tenant_id='tenant-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("DELETE FROM regulatory_audit WHERE tenant_id='tenant-a'")
        self.assertTrue(self.repo.verify_audit_chain('tenant-a'))

    def test_migration_is_idempotent_and_preserves_data(self):
        assessment = self._assessment()
        first = self.repo.connection.execute('SELECT COUNT(*) FROM schema_migrations').fetchone()[0]
        self.repo.close()
        reopened = SQLiteRegulatoryRepository(self.path)
        second = reopened.connection.execute('SELECT COUNT(*) FROM schema_migrations').fetchone()[0]
        self.assertEqual(first, second)
        self.assertEqual(reopened.get_scope_assessment('tenant-a', assessment.assessment_id), assessment)
        reopened.close()
        self.repo = SQLiteRegulatoryRepository(self.path)

    def test_transaction_failure_rolls_back_importer_and_audit(self):
        from regulatory.models import ImporterIdentity
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        with self.assertRaises(ValueError):
            self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Changed', 'DE'))
        self.assertEqual(self.repo.connection.execute("SELECT COUNT(*) FROM importers WHERE tenant_id='tenant-a'").fetchone()[0], 1)
        self.assertEqual(self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_audit WHERE event_type='IMPORTER_CREATED'").fetchone()[0], 1)

    def test_concurrent_lock_rejects_second_write_without_partial_rule(self):
        held = sqlite3.connect(self.path, isolation_level=None)
        held.execute('PRAGMA busy_timeout=0')
        held.execute('BEGIN IMMEDIATE')
        try:
            self.repo.connection.execute('PRAGMA busy_timeout=0')
            with self.assertRaises(sqlite3.OperationalError):
                self.repo.add_scope_rule(replace(iron_steel_rules('tenant-a')[0], scope_rule_id='LOCKED-NEW', regulation_version='v2'))
            self.assertIsNone(self.repo.connection.execute("SELECT 1 FROM regulatory_rules WHERE scope_rule_id='LOCKED-NEW'").fetchone())
        finally:
            held.rollback()
            held.close()


if __name__ == '__main__':
    unittest.main()
