import os
import sqlite3
import tempfile
import unittest
import json
from dataclasses import replace

from regulatory.catalog import REGULATION, iron_steel_rules
from regulatory.models import ScopeDecision, ScopeAssessment, ImporterIdentity, ImportTransaction, CustomsRepresentative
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
        locked_rule = replace(iron_steel_rules('tenant-a')[0], scope_rule_id='DIRECT-LOCKED')
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute(
                "INSERT INTO regulatory_rules VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (locked_rule.tenant_id, locked_rule.scope_rule_id, locked_rule.regulation_id, locked_rule.regulation_version,
                 locked_rule.cn_code, locked_rule.sector, locked_rule.code_level, locked_rule.description,
                 locked_rule.rule_type.value, locked_rule.description_condition, json.dumps(list(locked_rule.greenhouse_gases)),
                 locked_rule.effective_from, locked_rule.effective_to, locked_rule.source_title, locked_rule.source_url,
                 locked_rule.source_article_or_annex, locked_rule.publication_date, locked_rule.retrieved_at,
                 locked_rule.record_status, locked_rule.match_prefix, int(locked_rule.threshold_exempt)))
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("UPDATE regulatory_rules SET description='tampered' WHERE tenant_id='tenant-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("DELETE FROM regulatory_rules WHERE tenant_id='tenant-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("UPDATE ruleset_locks SET catalog_hash='tampered' WHERE tenant_id='tenant-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("DELETE FROM ruleset_locks WHERE tenant_id='tenant-a'")
        self.repo.add_scope_rule(replace(iron_steel_rules('tenant-a')[0], scope_rule_id='NEW-VERSION', regulation_version='v2'))

    def test_old_assessment_keeps_catalog_hash_and_can_be_revalidated(self):
        assessment = self._assessment()
        stored = self.repo.get_scope_assessment('tenant-a', assessment.assessment_id)
        self.assertEqual(stored.catalog_hash, assessment.catalog_hash)
        self.assertEqual(stored.assessment_fingerprint, assessment.assessment_fingerprint)
        self.assertEqual(self.repo.catalog_hash('tenant-a', REGULATION), stored.catalog_hash)
        self.assertTrue(self.repo.verify_ruleset_lock('tenant-a', REGULATION))
        lock_event = self.repo.connection.execute("SELECT entity_type, entity_id FROM regulatory_audit WHERE event_type='RULESET_LOCKED'").fetchone()
        self.assertEqual((lock_event[0], lock_event[1]), ('RULESET', REGULATION))

    def test_assessment_is_append_only_and_forged_save_rolls_back(self):
        assessment = self._assessment()
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute("UPDATE scope_assessments SET reason='tampered' WHERE assessment_id=?", (assessment.assessment_id,))
        forged = ScopeAssessment('tenant-a', '7301', '2026-01-01', REGULATION, ScopeDecision.EXCLUDED, assessment.matched_rule_ids)
        with self.assertRaises(ValueError):
            self.repo.save_scope_assessment(forged)
        self.assertEqual(self.repo.connection.execute('SELECT COUNT(*) FROM scope_assessments').fetchone()[0], 1)

    def test_duplicate_transaction_does_not_duplicate_mass_or_audit(self):
        assessment = self._assessment()
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        item = ImportTransaction('tx', 'imp', 2026, '7301', 60, 'tonne', assessment.decision, 'iron_and_steel', scope_assessment=assessment)
        self.repo.add_import('tenant-a', item)
        with self.assertRaises(ValueError):
            self.repo.add_import('tenant-a', item)
        self.assertEqual(len(self.repo.list_imports('tenant-a', 'imp', 2026, REGULATION)), 1)
        self.assertEqual(self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_audit WHERE event_type='IMPORT_TRANSACTION_CREATED'").fetchone()[0], 1)
        self.assertEqual(self.imp.assess('tenant-a', 'imp', 2026, REGULATION).cumulative_mass, 60)

    def test_import_transaction_importer_and_representative_are_append_only(self):
        assessment = self._assessment()
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        self.repo.save_representative('tenant-a', CustomsRepresentative('rep', 'Representative', 'DE', 'imp'))
        item = ImportTransaction('tx', 'imp', 2026, '7301', 1, 'tonne', assessment.decision, 'iron_and_steel', 'rep', assessment)
        self.repo.add_import('tenant-a', item)
        statements = (
            "UPDATE import_transactions SET net_mass=99 WHERE transaction_id='tx'",
            "DELETE FROM import_transactions WHERE transaction_id='tx'",
            "UPDATE importers SET legal_name='tampered' WHERE importer_id='imp'",
            "DELETE FROM importers WHERE importer_id='imp'",
            "UPDATE representatives SET legal_name='tampered' WHERE representative_id='rep'",
            "DELETE FROM representatives WHERE representative_id='rep'",
        )
        for statement in statements:
            with self.assertRaises(sqlite3.IntegrityError):
                self.repo.connection.execute(statement)
        self.assertTrue(self.repo.verify_audit_chain('tenant-a'))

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

    def test_failed_migration_rolls_back_schema_and_can_retry(self):
        migration_path = os.path.join(self.tmp.name, 'failed-migration.sqlite3')
        connection = sqlite3.connect(migration_path, isolation_level=None)
        def fail(version, index):
            if version == 1 and index == 3:
                raise RuntimeError('artificial migration failure')
        with self.assertRaises(RuntimeError):
            SQLiteRegulatoryRepository(connection=connection, migration_failure_hook=fail)
        self.assertEqual(connection.execute('SELECT COUNT(*) FROM schema_migrations').fetchone()[0], 0)
        self.assertIsNone(connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='regulatory_rules'").fetchone())
        SQLiteRegulatoryRepository(connection=connection)
        self.assertEqual(connection.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0], 2)
        connection.close()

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
