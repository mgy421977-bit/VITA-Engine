import os
import sqlite3
import tempfile
import unittest
import json
from dataclasses import replace

from regulatory.catalog import REGULATION, iron_steel_rules
from regulatory.models import ScopeDecision, ScopeAssessment, ImporterIdentity, ImportTransaction, CustomsRepresentative, ImporterYearDataset, DatasetStatus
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

    def test_each_successful_rule_add_has_rule_audit_and_duplicate_has_none(self):
        rule = replace(iron_steel_rules('tenant-a')[0], scope_rule_id='AUDITED-V2', regulation_version='v2')
        before = self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_audit WHERE event_type='RULE_ADDED'").fetchone()[0]
        self.repo.add_scope_rule(rule)
        events = self.repo.connection.execute(
            "SELECT entity_type, entity_id, regulation_version, event_payload FROM regulatory_audit WHERE event_type='RULE_ADDED' AND entity_id=?",
            (rule.scope_rule_id,),
        ).fetchall()
        self.assertEqual(len(events), 1)
        self.assertEqual((events[0][0], events[0][1], events[0][2]), ('RULE', rule.scope_rule_id, rule.regulation_version))
        self.assertEqual(json.loads(events[0][3])['scope_rule_id'], rule.scope_rule_id)
        with self.assertRaises(ValueError):
            self.repo.add_scope_rule(rule)
        self.assertEqual(self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_audit WHERE event_type='RULE_ADDED'").fetchone()[0], before + 1)

    def test_direct_sql_insert_into_unlocked_ruleset_is_rejected_and_not_audited(self):
        rule = replace(iron_steel_rules('tenant-a')[0], scope_rule_id='SQL-BYPASS', regulation_version='v2')
        before = self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_audit WHERE event_type='RULE_ADDED'").fetchone()[0]
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.connection.execute(
                "INSERT INTO regulatory_rules VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (rule.tenant_id, rule.scope_rule_id, rule.regulation_id, rule.regulation_version, rule.cn_code,
                 rule.sector, rule.code_level, rule.description, rule.rule_type.value, rule.description_condition,
                 json.dumps(list(rule.greenhouse_gases)), rule.effective_from, rule.effective_to, rule.source_title,
                 rule.source_url, rule.source_article_or_annex, rule.publication_date, rule.retrieved_at,
                 rule.record_status, rule.match_prefix, int(rule.threshold_exempt)),
            )
        self.assertEqual(self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_rules WHERE scope_rule_id='SQL-BYPASS'").fetchone()[0], 0)
        self.assertEqual(self.repo.connection.execute("SELECT COUNT(*) FROM regulatory_audit WHERE event_type='RULE_ADDED'").fetchone()[0], before)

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
        self.assertEqual(connection.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0], 4)
        connection.close()

    def test_failed_migration_two_rolls_back_only_migration_two_and_retries(self):
        migration_path = os.path.join(self.tmp.name, 'migration-two.sqlite3')
        seed = SQLiteRegulatoryRepository(migration_path)
        seed.save_importer('tenant-a', ImporterIdentity('existing', 'Existing', 'DE'))
        seed.close()
        connection = sqlite3.connect(migration_path, isolation_level=None)
        for trigger in ('scope_assessments_no_update', 'scope_assessments_no_delete', 'regulatory_audit_no_update',
                        'regulatory_audit_no_delete', 'locked_rules_no_insert', 'locked_rules_no_update',
                        'locked_rules_no_delete', 'ruleset_locks_no_update', 'ruleset_locks_no_delete',
                        'import_transactions_no_update', 'import_transactions_no_delete', 'importers_no_update',
                        'importers_no_delete', 'representatives_no_update', 'representatives_no_delete',
                        'regulatory_rules_authorized_insert'):
            connection.execute(f'DROP TRIGGER IF EXISTS {trigger}')
        connection.execute('DELETE FROM schema_migrations WHERE version>=2')
        def fail(version, index):
            if version == 2 and index == 4:
                raise RuntimeError('artificial migration two failure')
        with self.assertRaises(RuntimeError):
            SQLiteRegulatoryRepository(connection=connection, migration_failure_hook=fail)
        self.assertEqual(connection.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0], 1)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM importers WHERE importer_id='existing'").fetchone()[0], 1)
        self.assertIsNone(connection.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' AND name='regulatory_audit_no_update'").fetchone())
        SQLiteRegulatoryRepository(connection=connection)
        self.assertEqual(connection.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0], 4)
        self.assertIsNotNone(connection.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' AND name='regulatory_audit_no_update'").fetchone())
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM importers WHERE importer_id='existing'").fetchone()[0], 1)
        connection.close()

    def test_importer_year_dataset_identity_lifecycle_and_persistence(self):
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        dataset = self.repo.create_importer_year_dataset(ImporterYearDataset('ds-2026', 'tenant-a', 'imp', 2026))
        self.assertEqual(dataset.status, DatasetStatus.DRAFT)
        self.assertEqual(dataset.revision, 1)
        dataset = self.repo.transition_importer_year_dataset('tenant-a', 'ds-2026', DatasetStatus.IN_PROGRESS)
        dataset = self.repo.transition_importer_year_dataset('tenant-a', 'ds-2026', DatasetStatus.RECONCILIATION_PENDING)
        dataset = self.repo.transition_importer_year_dataset('tenant-a', 'ds-2026', DatasetStatus.COMPLETE)
        self.assertEqual(dataset.revision, 4)
        dataset = self.repo.transition_importer_year_dataset('tenant-a', 'ds-2026', DatasetStatus.REOPENED)
        self.assertEqual(dataset.status, DatasetStatus.REOPENED)
        self.repo.close()
        reopened = SQLiteRegulatoryRepository(self.path)
        self.assertEqual(reopened.get_importer_year_dataset('tenant-a', 'ds-2026'), dataset)
        reopened.close()
        self.repo = SQLiteRegulatoryRepository(self.path)

    def test_dataset_duplicate_identity_and_invalid_transitions_are_rejected(self):
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        self.repo.create_importer_year_dataset(ImporterYearDataset('ds-2026', 'tenant-a', 'imp', 2026))
        with self.assertRaises(ValueError):
            self.repo.create_importer_year_dataset(ImporterYearDataset('ds-duplicate', 'tenant-a', 'imp', 2026))
        with self.assertRaises(ValueError):
            self.repo.transition_importer_year_dataset('tenant-a', 'ds-2026', DatasetStatus.COMPLETE)
        self.assertEqual(self.repo.connection.execute('SELECT COUNT(*) FROM importer_year_datasets').fetchone()[0], 1)

    def test_dataset_tenant_and_importer_isolation(self):
        self.repo.save_importer('tenant-a', ImporterIdentity('imp-a', 'Importer A', 'DE'))
        self.repo.save_importer('tenant-b', ImporterIdentity('imp-b', 'Importer B', 'FR'))
        self.repo.create_importer_year_dataset(ImporterYearDataset('ds-a', 'tenant-a', 'imp-a', 2026))
        self.repo.create_importer_year_dataset(ImporterYearDataset('ds-b', 'tenant-b', 'imp-b', 2026))
        self.assertIsNone(self.repo.get_importer_year_dataset('tenant-b', 'ds-a'))
        with self.assertRaises(RegulatoryIsolationError):
            self.repo.transition_importer_year_dataset('tenant-b', 'ds-a', DatasetStatus.IN_PROGRESS)
        with self.assertRaises(RegulatoryIsolationError):
            self.repo.create_importer_year_dataset(ImporterYearDataset('bad', 'tenant-a', 'imp-b', 2026))
        self.assertEqual(self.repo.connection.execute('SELECT COUNT(*) FROM importer_year_datasets').fetchone()[0], 2)

    def test_dataset_audit_chain_records_create_and_status_events(self):
        self.repo.save_importer('tenant-a', ImporterIdentity('imp', 'Importer', 'DE'))
        self.repo.create_importer_year_dataset(ImporterYearDataset('ds-2026', 'tenant-a', 'imp', 2026, regulation_version=REGULATION))
        self.repo.transition_importer_year_dataset('tenant-a', 'ds-2026', DatasetStatus.IN_PROGRESS)
        events = self.repo.connection.execute(
            "SELECT event_type, entity_type, entity_id FROM regulatory_audit WHERE entity_type='IMPORTER_YEAR_DATASET' ORDER BY audit_event_id"
        ).fetchall()
        self.assertEqual([(x[0], x[1], x[2]) for x in events], [
            ('IMPORTER_YEAR_DATASET_CREATED', 'IMPORTER_YEAR_DATASET', 'ds-2026'),
            ('IMPORTER_YEAR_DATASET_STATUS_CHANGED', 'IMPORTER_YEAR_DATASET', 'ds-2026'),
        ])
        self.assertTrue(self.repo.verify_audit_chain('tenant-a'))

    def test_failed_migration_four_rolls_back_and_retries(self):
        migration_path = os.path.join(self.tmp.name, 'migration-four.sqlite3')
        seed = SQLiteRegulatoryRepository(migration_path)
        seed.save_importer('tenant-a', ImporterIdentity('existing', 'Existing', 'DE'))
        seed.close()
        connection = sqlite3.connect(migration_path, isolation_level=None)
        for trigger in ('importer_year_datasets_authorized_insert', 'importer_year_datasets_authorized_update', 'importer_year_datasets_no_delete'):
            connection.execute(f'DROP TRIGGER IF EXISTS {trigger}')
        connection.execute('DROP TABLE importer_year_datasets')
        connection.execute('DELETE FROM schema_migrations WHERE version=4')
        def fail(version, index):
            if version == 4 and index == 2:
                raise RuntimeError('artificial migration four failure')
        with self.assertRaises(RuntimeError):
            SQLiteRegulatoryRepository(connection=connection, migration_failure_hook=fail)
        self.assertEqual(connection.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0], 3)
        self.assertIsNone(connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='importer_year_datasets'").fetchone())
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM importers WHERE importer_id='existing'").fetchone()[0], 1)
        SQLiteRegulatoryRepository(connection=connection)
        self.assertEqual(connection.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0], 4)
        self.assertIsNotNone(connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='importer_year_datasets'").fetchone())
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM importers WHERE importer_id='existing'").fetchone()[0], 1)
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
