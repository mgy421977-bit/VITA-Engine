from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
from typing import Iterator

from regulatory.models import (
    CNScopeRule, CustomsRepresentative, ImportTransaction, ImporterIdentity,
    ImporterRole, RuleType, ScopeAssessment, ScopeDecision, DatasetStatus, ImporterYearDataset, normalize_cn_code,
    ruleset_catalog_hash,
)
from regulatory.services import RegulatoryIsolationError, RegulatoryRepository, _calculate_scope

MIGRATION_VERSION = 4


class SQLiteRegulatoryRepository(RegulatoryRepository):
    """Tenant-scoped, append-oriented SQLite implementation of the regulatory repository.

    Rule INSERTs are fail-closed at the connection/trigger boundary unless the
    repository authorization scope is active. This does not protect against a
    party with full SQLite file or database-administrator access.
    """

    def __init__(self, database: str = ":memory:", connection: sqlite3.Connection | None = None, migration_failure_hook=None):
        self._owns_connection = connection is None
        self.connection = connection or sqlite3.connect(database, isolation_level=None, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA busy_timeout = 5000")
        self._migration_failure_hook = migration_failure_hook
        self._rule_write_depth = 0
        self._dataset_write_depth = 0
        self.connection.create_function('regulatory_rule_write_authorized', 0, lambda: int(self._rule_write_depth > 0))
        self.connection.create_function('importer_year_dataset_write_authorized', 0, lambda: int(self._dataset_write_depth > 0))
        self._migrate()

    def close(self) -> None:
        if self._owns_connection:
            self.connection.close()

    @contextmanager
    def _write_transaction(self) -> Iterator[sqlite3.Connection]:
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            yield self.connection
        except Exception:
            self.connection.rollback()
            raise
        else:
            self.connection.commit()

    def _migrate(self) -> None:
        self.connection.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
        current = self.connection.execute("SELECT COALESCE(MAX(version), 0) FROM schema_migrations").fetchone()[0]
        if current < 1:
            statements = [
            """CREATE TABLE IF NOT EXISTS regulatory_rules (
                tenant_id TEXT NOT NULL, scope_rule_id TEXT NOT NULL, regulation_id TEXT NOT NULL,
                regulation_version TEXT NOT NULL, cn_code TEXT NOT NULL, sector TEXT NOT NULL,
                code_level INTEGER NOT NULL, description TEXT NOT NULL, rule_type TEXT NOT NULL,
                description_condition TEXT, greenhouse_gases TEXT NOT NULL, effective_from TEXT NOT NULL,
                effective_to TEXT, source_title TEXT NOT NULL, source_url TEXT NOT NULL,
                source_article_or_annex TEXT NOT NULL, publication_date TEXT NOT NULL,
                retrieved_at TEXT NOT NULL, record_status TEXT NOT NULL, match_prefix TEXT,
                threshold_exempt INTEGER NOT NULL CHECK(threshold_exempt IN (0,1)),
                PRIMARY KEY (tenant_id, regulation_version, scope_rule_id)
            )""",
            """CREATE TABLE IF NOT EXISTS ruleset_locks (
                tenant_id TEXT NOT NULL, regulation_version TEXT NOT NULL, catalog_hash TEXT NOT NULL,
                locked_at TEXT NOT NULL, PRIMARY KEY (tenant_id, regulation_version)
            )""",
            """CREATE TABLE IF NOT EXISTS scope_assessments (
                assessment_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, cn_code TEXT NOT NULL,
                evaluation_date TEXT NOT NULL, regulation_version TEXT NOT NULL, decision TEXT NOT NULL,
                matched_rule_ids TEXT NOT NULL, product_description TEXT, threshold_exempt INTEGER NOT NULL,
                assessment_fingerprint TEXT NOT NULL, catalog_hash TEXT NOT NULL, reason TEXT NOT NULL,
                missing_information TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE (tenant_id, assessment_id)
            )""",
            """CREATE TABLE IF NOT EXISTS importers (
                tenant_id TEXT NOT NULL, importer_id TEXT NOT NULL, legal_name TEXT NOT NULL,
                eu_country TEXT NOT NULL, role TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY (tenant_id, importer_id)
            )""",
            """CREATE TABLE IF NOT EXISTS representatives (
                tenant_id TEXT NOT NULL, representative_id TEXT NOT NULL, importer_id TEXT NOT NULL,
                legal_name TEXT NOT NULL, eu_country TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY (tenant_id, representative_id),
                FOREIGN KEY (tenant_id, importer_id) REFERENCES importers(tenant_id, importer_id)
            )""",
            """CREATE TABLE IF NOT EXISTS import_transactions (
                tenant_id TEXT NOT NULL, transaction_id TEXT NOT NULL, importer_id TEXT NOT NULL,
                calendar_year INTEGER NOT NULL, cn_code TEXT NOT NULL, net_mass REAL NOT NULL,
                unit TEXT NOT NULL, scope_decision TEXT NOT NULL, assessment_id TEXT NOT NULL,
                representative_id TEXT, created_at TEXT NOT NULL,
                PRIMARY KEY (tenant_id, transaction_id),
                FOREIGN KEY (tenant_id, importer_id) REFERENCES importers(tenant_id, importer_id),
                FOREIGN KEY (tenant_id, assessment_id) REFERENCES scope_assessments(tenant_id, assessment_id),
                FOREIGN KEY (tenant_id, representative_id) REFERENCES representatives(tenant_id, representative_id)
            )""",
            """CREATE TABLE IF NOT EXISTS regulatory_audit (
                audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id TEXT NOT NULL,
                entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, event_type TEXT NOT NULL,
                event_timestamp TEXT NOT NULL, actor_id TEXT, regulation_version TEXT,
                event_payload TEXT NOT NULL, previous_event_hash TEXT NOT NULL, event_hash TEXT NOT NULL UNIQUE
            )""",
            "CREATE INDEX IF NOT EXISTS idx_rules_tenant_version ON regulatory_rules(tenant_id, regulation_version)",
            "CREATE INDEX IF NOT EXISTS idx_assessments_tenant_version ON scope_assessments(tenant_id, regulation_version)",
            "CREATE INDEX IF NOT EXISTS idx_imports_tenant_importer_year ON import_transactions(tenant_id, importer_id, calendar_year)",
            ]
            self._apply_migration(1, statements)
            current = 1
        if current < 2:
            statements = [
            "CREATE TRIGGER IF NOT EXISTS scope_assessments_no_update BEFORE UPDATE ON scope_assessments BEGIN SELECT RAISE(ABORT, 'scope assessments are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS scope_assessments_no_delete BEFORE DELETE ON scope_assessments BEGIN SELECT RAISE(ABORT, 'scope assessments are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS regulatory_audit_no_update BEFORE UPDATE ON regulatory_audit BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS regulatory_audit_no_delete BEFORE DELETE ON regulatory_audit BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END",
            """CREATE TRIGGER IF NOT EXISTS locked_rules_no_insert BEFORE INSERT ON regulatory_rules
            WHEN EXISTS (SELECT 1 FROM ruleset_locks l WHERE l.tenant_id=NEW.tenant_id AND l.regulation_version=NEW.regulation_version)
            BEGIN SELECT RAISE(ABORT, 'locked ruleset cannot receive new rules'); END""",
            """CREATE TRIGGER IF NOT EXISTS locked_rules_no_update BEFORE UPDATE ON regulatory_rules
            WHEN EXISTS (SELECT 1 FROM ruleset_locks l WHERE l.tenant_id=OLD.tenant_id AND l.regulation_version=OLD.regulation_version)
            BEGIN SELECT RAISE(ABORT, 'locked ruleset cannot be changed'); END""",
            """CREATE TRIGGER IF NOT EXISTS locked_rules_no_delete BEFORE DELETE ON regulatory_rules
            WHEN EXISTS (SELECT 1 FROM ruleset_locks l WHERE l.tenant_id=OLD.tenant_id AND l.regulation_version=OLD.regulation_version)
            BEGIN SELECT RAISE(ABORT, 'locked ruleset cannot be changed'); END""",
            "CREATE TRIGGER IF NOT EXISTS ruleset_locks_no_update BEFORE UPDATE ON ruleset_locks BEGIN SELECT RAISE(ABORT, 'ruleset locks are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS ruleset_locks_no_delete BEFORE DELETE ON ruleset_locks BEGIN SELECT RAISE(ABORT, 'ruleset locks are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS import_transactions_no_update BEFORE UPDATE ON import_transactions BEGIN SELECT RAISE(ABORT, 'import transactions are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS import_transactions_no_delete BEFORE DELETE ON import_transactions BEGIN SELECT RAISE(ABORT, 'import transactions are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS importers_no_update BEFORE UPDATE ON importers BEGIN SELECT RAISE(ABORT, 'importers are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS importers_no_delete BEFORE DELETE ON importers BEGIN SELECT RAISE(ABORT, 'importers are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS representatives_no_update BEFORE UPDATE ON representatives BEGIN SELECT RAISE(ABORT, 'representatives are append-only'); END",
            "CREATE TRIGGER IF NOT EXISTS representatives_no_delete BEFORE DELETE ON representatives BEGIN SELECT RAISE(ABORT, 'representatives are append-only'); END",
            ]
            self._apply_migration(2, statements)
            current = 2
        if current < 3:
            self._apply_migration(3, [
                """CREATE TRIGGER IF NOT EXISTS regulatory_rules_authorized_insert BEFORE INSERT ON regulatory_rules
                WHEN regulatory_rule_write_authorized() <> 1
                BEGIN SELECT RAISE(ABORT, 'rules must be added through repository'); END""",
            ])
            current = 3
        if current < 4:
            self._apply_migration(4, [
                """CREATE TABLE IF NOT EXISTS importer_year_datasets (
                    dataset_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, importer_id TEXT NOT NULL,
                    calendar_year INTEGER NOT NULL, status TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL, revision INTEGER NOT NULL,
                    regulation_version TEXT,
                    UNIQUE (tenant_id, importer_id, calendar_year),
                    FOREIGN KEY (tenant_id, importer_id) REFERENCES importers(tenant_id, importer_id)
                )""",
                """CREATE TRIGGER IF NOT EXISTS importer_year_datasets_authorized_insert BEFORE INSERT ON importer_year_datasets
                WHEN importer_year_dataset_write_authorized() <> 1
                BEGIN SELECT RAISE(ABORT, 'datasets must be created through repository'); END""",
                """CREATE TRIGGER IF NOT EXISTS importer_year_datasets_authorized_update BEFORE UPDATE ON importer_year_datasets
                WHEN importer_year_dataset_write_authorized() <> 1
                BEGIN SELECT RAISE(ABORT, 'datasets must change status through repository'); END""",
                "CREATE TRIGGER IF NOT EXISTS importer_year_datasets_no_delete BEFORE DELETE ON importer_year_datasets BEGIN SELECT RAISE(ABORT, 'datasets are append-only'); END",
                "CREATE INDEX IF NOT EXISTS idx_datasets_tenant_importer_year ON importer_year_datasets(tenant_id, importer_id, calendar_year)",
            ])

    def _apply_migration(self, version: int, statements: list[str]) -> None:
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            for index, statement in enumerate(statements, start=1):
                self.connection.execute(statement)
                if self._migration_failure_hook:
                    self._migration_failure_hook(version, index)
            self.connection.execute("INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)", (version, self._now()))
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    @contextmanager
    def _authorized_rule_write(self) -> Iterator[None]:
        self._rule_write_depth += 1
        try:
            yield
        finally:
            self._rule_write_depth -= 1

    @contextmanager
    def _authorized_dataset_write(self) -> Iterator[None]:
        self._dataset_write_depth += 1
        try:
            yield
        finally:
            self._dataset_write_depth -= 1

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="microseconds")

    @staticmethod
    def _rule_from_row(row: sqlite3.Row) -> CNScopeRule:
        return CNScopeRule(
            tenant_id=row['tenant_id'], scope_rule_id=row['scope_rule_id'], regulation_id=row['regulation_id'],
            regulation_version=row['regulation_version'], sector=row['sector'], cn_code=row['cn_code'],
            code_level=row['code_level'], description=row['description'], rule_type=RuleType(row['rule_type']),
            description_condition=row['description_condition'], greenhouse_gases=tuple(json.loads(row['greenhouse_gases'])),
            effective_from=row['effective_from'], effective_to=row['effective_to'], source_title=row['source_title'],
            source_url=row['source_url'], source_article_or_annex=row['source_article_or_annex'],
            publication_date=row['publication_date'], retrieved_at=row['retrieved_at'], record_status=row['record_status'],
            match_prefix=row['match_prefix'], threshold_exempt=bool(row['threshold_exempt']))

    def _append_audit(self, tenant_id: str, entity_type: str, entity_id: str, event_type: str,
                      regulation_version: str | None, payload: dict, actor_id: str | None = None) -> None:
        actor_id = actor_id or 'system'
        previous = self.connection.execute(
            "SELECT event_hash FROM regulatory_audit WHERE tenant_id=? ORDER BY audit_event_id DESC LIMIT 1", (tenant_id,)
        ).fetchone()
        previous_hash = previous[0] if previous else ''
        timestamp = self._now()
        event_payload = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
        canonical = json.dumps({
            'tenant_id': tenant_id, 'entity_type': entity_type, 'entity_id': entity_id,
            'event_type': event_type, 'event_timestamp': timestamp, 'actor_id': actor_id,
            'regulation_version': regulation_version, 'event_payload': event_payload,
            'previous_event_hash': previous_hash,
        }, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
        event_hash = hashlib.sha256(canonical.encode()).hexdigest()
        self.connection.execute(
            "INSERT INTO regulatory_audit(tenant_id,entity_type,entity_id,event_type,event_timestamp,actor_id,regulation_version,event_payload,previous_event_hash,event_hash) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tenant_id, entity_type, entity_id, event_type, timestamp, actor_id, regulation_version, event_payload, previous_hash, event_hash),
        )

    def add_scope_rule(self, rule: CNScopeRule) -> None:
        with self._write_transaction():
            if self.connection.execute("SELECT 1 FROM ruleset_locks WHERE tenant_id=? AND regulation_version=?", (rule.tenant_id, rule.regulation_version)).fetchone():
                raise ValueError('Kilitli regulation version değiştirilemez; yeni sürüm oluşturulmalı.')
            first_rule = self.connection.execute(
                "SELECT 1 FROM regulatory_rules WHERE tenant_id=? AND regulation_version=? LIMIT 1",
                (rule.tenant_id, rule.regulation_version),
            ).fetchone() is None
            try:
                with self._authorized_rule_write():
                    self.connection.execute("INSERT INTO regulatory_rules VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                        rule.tenant_id, rule.scope_rule_id, rule.regulation_id, rule.regulation_version, rule.cn_code,
                        rule.sector, rule.code_level, rule.description, rule.rule_type.value, rule.description_condition,
                        json.dumps(list(rule.greenhouse_gases), ensure_ascii=False, separators=(',', ':')), rule.effective_from,
                        rule.effective_to, rule.source_title, rule.source_url, rule.source_article_or_annex,
                        rule.publication_date, rule.retrieved_at, rule.record_status, rule.match_prefix, int(rule.threshold_exempt)))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Mükerrer regulatory kural kimliği.') from exc
            rule_hash = ruleset_catalog_hash([rule])
            if first_rule:
                self._append_audit(rule.tenant_id, 'RULESET', rule.regulation_version, 'RULESET_CREATED', rule.regulation_version, {'scope_rule_id': rule.scope_rule_id})
            self._append_audit(rule.tenant_id, 'RULE', rule.scope_rule_id, 'RULE_ADDED', rule.regulation_version, {'scope_rule_id': rule.scope_rule_id, 'rule_hash': rule_hash})

    def list_scope_rules(self, tenant_id: str, regulation_version: str) -> list[CNScopeRule]:
        rows = self.connection.execute("SELECT * FROM regulatory_rules WHERE tenant_id=? AND regulation_version=? AND record_status='active' ORDER BY scope_rule_id", (tenant_id, regulation_version)).fetchall()
        return [self._rule_from_row(row) for row in rows]

    def catalog_hash(self, tenant_id: str, regulation_version: str) -> str:
        return ruleset_catalog_hash(self.list_scope_rules(tenant_id, regulation_version))

    def verify_ruleset_lock(self, tenant_id: str, regulation_version: str) -> bool:
        row = self.connection.execute(
            "SELECT catalog_hash FROM ruleset_locks WHERE tenant_id=? AND regulation_version=?",
            (tenant_id, regulation_version),
        ).fetchone()
        return bool(row and row['catalog_hash'] == self.catalog_hash(tenant_id, regulation_version))

    @staticmethod
    def _assessment_from_row(row: sqlite3.Row) -> ScopeAssessment:
        return ScopeAssessment(
            tenant_id=row['tenant_id'], cn_code=row['cn_code'], evaluation_date=row['evaluation_date'],
            regulation_version=row['regulation_version'], decision=ScopeDecision(row['decision']),
            matched_rule_ids=tuple(json.loads(row['matched_rule_ids'])),
            missing_information=tuple(json.loads(row['missing_information'])), reason=row['reason'],
            assessment_id=row['assessment_id'], assessment_fingerprint=row['assessment_fingerprint'],
            product_description=row['product_description'], threshold_exempt=bool(row['threshold_exempt']),
            catalog_hash=row['catalog_hash'])

    def save_scope_assessment(self, assessment: ScopeAssessment) -> None:
        with self._write_transaction():
            if assessment.assessment_id != assessment.identity() or assessment.fingerprint() != assessment.assessment_fingerprint:
                raise ValueError('Scope assessment bütünlük doğrulaması başarısız.')
            catalog_hash = self.catalog_hash(assessment.tenant_id, assessment.regulation_version)
            if assessment.catalog_hash and assessment.catalog_hash != catalog_hash:
                raise ValueError('Scope assessment katalog hash doğrulaması başarısız.')
            if assessment.decision is not ScopeDecision.INSUFFICIENT_CODE:
                decision, ids, _, exempt = _calculate_scope(self.list_scope_rules(assessment.tenant_id, assessment.regulation_version), assessment.cn_code, assessment.evaluation_date, assessment.product_description)
                if decision != assessment.decision or ids != assessment.matched_rule_ids or exempt != assessment.threshold_exempt:
                    raise ValueError('Scope assessment aktif katalogdan türemiyor.')
            existing = self.connection.execute("SELECT * FROM scope_assessments WHERE assessment_id=?", (assessment.assessment_id,)).fetchone()
            if existing:
                if self._assessment_from_row(existing) != assessment:
                    raise ValueError('Scope assessment geçmişi değiştirilemez.')
                return
            stored = ScopeAssessment(
                tenant_id=assessment.tenant_id, cn_code=assessment.cn_code, evaluation_date=assessment.evaluation_date,
                regulation_version=assessment.regulation_version, decision=assessment.decision,
                matched_rule_ids=assessment.matched_rule_ids, missing_information=assessment.missing_information,
                reason=assessment.reason, assessment_id=assessment.assessment_id,
                assessment_fingerprint=assessment.assessment_fingerprint, product_description=assessment.product_description,
                threshold_exempt=assessment.threshold_exempt, catalog_hash=catalog_hash)
            self.connection.execute("INSERT INTO scope_assessments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                stored.assessment_id, stored.tenant_id, stored.cn_code, stored.evaluation_date, stored.regulation_version,
                stored.decision.value, json.dumps(list(stored.matched_rule_ids), ensure_ascii=False), stored.product_description,
                int(stored.threshold_exempt), stored.assessment_fingerprint, catalog_hash, stored.reason,
                json.dumps(list(stored.missing_information), ensure_ascii=False), self._now()))
            self._append_audit(stored.tenant_id, 'RULESET', stored.regulation_version, 'RULESET_LOCKED', stored.regulation_version, {'catalog_hash': catalog_hash})
            self.connection.execute("INSERT INTO ruleset_locks VALUES (?,?,?,?)", (stored.tenant_id, stored.regulation_version, catalog_hash, self._now()))
            self._append_audit(stored.tenant_id, 'SCOPE_ASSESSMENT', stored.assessment_id, 'SCOPE_ASSESSMENT_CREATED', stored.regulation_version, {'catalog_hash': catalog_hash, 'cn_code': stored.cn_code})

    def get_scope_assessment(self, tenant_id: str, assessment_id: str) -> ScopeAssessment | None:
        row = self.connection.execute("SELECT * FROM scope_assessments WHERE tenant_id=? AND assessment_id=?", (tenant_id, assessment_id)).fetchone()
        return self._assessment_from_row(row) if row else None

    def save_importer(self, tenant_id: str, importer: ImporterIdentity) -> None:
        with self._write_transaction():
            try:
                self.connection.execute("INSERT INTO importers VALUES (?,?,?,?,?,?)", (tenant_id, importer.importer_id, importer.legal_name, importer.eu_country, importer.role.value, self._now()))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Mükerrer importer kimliği.') from exc
            self._append_audit(tenant_id, 'IMPORTER', importer.importer_id, 'IMPORTER_CREATED', None, {'legal_name': importer.legal_name})

    def get_importer(self, tenant_id: str, importer_id: str) -> ImporterIdentity | None:
        row = self.connection.execute("SELECT * FROM importers WHERE tenant_id=? AND importer_id=?", (tenant_id, importer_id)).fetchone()
        return ImporterIdentity(row['importer_id'], row['legal_name'], row['eu_country'], ImporterRole(row['role'])) if row else None

    def save_representative(self, tenant_id: str, representative: CustomsRepresentative) -> None:
        with self._write_transaction():
            if self.get_importer(tenant_id, representative.importer_id) is None:
                raise RegulatoryIsolationError('Temsil edilen ithalatçı tenant içinde bulunamadı.')
            try:
                self.connection.execute("INSERT INTO representatives VALUES (?,?,?,?,?,?)", (tenant_id, representative.representative_id, representative.importer_id, representative.legal_name, representative.eu_country, self._now()))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Mükerrer temsilci kimliği.') from exc
            self._append_audit(tenant_id, 'REPRESENTATIVE', representative.representative_id, 'REPRESENTATIVE_CREATED', None, {'importer_id': representative.importer_id})

    def get_representative(self, tenant_id: str, representative_id: str) -> CustomsRepresentative | None:
        row = self.connection.execute("SELECT * FROM representatives WHERE tenant_id=? AND representative_id=?", (tenant_id, representative_id)).fetchone()
        return CustomsRepresentative(row['representative_id'], row['legal_name'], row['eu_country'], row['importer_id']) if row else None

    def add_import(self, tenant_id: str, item: ImportTransaction) -> None:
        with self._write_transaction():
            if self.get_importer(tenant_id, item.importer_id) is None:
                raise RegulatoryIsolationError('İthalatçı tenant içinde bulunamadı.')
            if item.representative_id and self.get_representative(tenant_id, item.representative_id) is None:
                raise RegulatoryIsolationError('Gümrük temsilcisi tenant içinde bulunamadı.')
            assessment = item.scope_assessment
            if assessment is None or self.get_scope_assessment(tenant_id, assessment.assessment_id) != assessment:
                raise ValueError('Scope assessment repository içinde doğrulanmamış.')
            if assessment.cn_code != normalize_cn_code(item.cn_code) or assessment.decision != item.scope_decision or assessment.evaluation_date[:4] != str(item.calendar_year):
                raise ValueError('Transaction ve scope assessment uyuşmuyor.')
            try:
                self.connection.execute("INSERT INTO import_transactions VALUES (?,?,?,?,?,?,?,?,?,?,?)", (tenant_id, item.transaction_id, item.importer_id, item.calendar_year, normalize_cn_code(item.cn_code), float(item.net_mass), item.unit, item.scope_decision.value, assessment.assessment_id, item.representative_id, self._now()))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Mükerrer import transaction kimliği.') from exc
            self._append_audit(tenant_id, 'IMPORT_TRANSACTION', item.transaction_id, 'IMPORT_TRANSACTION_CREATED', assessment.regulation_version, {'importer_id': item.importer_id, 'calendar_year': item.calendar_year})

    def list_imports(self, tenant_id: str, importer_id: str, year: int, regulation_version: str | None = None) -> list[ImportTransaction]:
        query = "SELECT i.*, a.* FROM import_transactions i JOIN scope_assessments a ON a.assessment_id=i.assessment_id AND a.tenant_id=i.tenant_id WHERE i.tenant_id=? AND i.importer_id=? AND i.calendar_year=?"
        args: list[object] = [tenant_id, importer_id, year]
        if regulation_version is not None:
            query += " AND a.regulation_version=?"; args.append(regulation_version)
        rows = self.connection.execute(query + " ORDER BY i.transaction_id", args).fetchall()
        return [ImportTransaction(row['transaction_id'], row['importer_id'], row['calendar_year'], row['cn_code'], row['net_mass'], row['unit'], ScopeDecision(row['scope_decision']), 'stored', row['representative_id'], self._assessment_from_row(row)) for row in rows]

    @staticmethod
    def _dataset_from_row(row: sqlite3.Row) -> ImporterYearDataset:
        return ImporterYearDataset(
            dataset_id=row['dataset_id'], tenant_id=row['tenant_id'], importer_id=row['importer_id'],
            calendar_year=row['calendar_year'], status=DatasetStatus(row['status']),
            created_at=row['created_at'], updated_at=row['updated_at'], revision=row['revision'],
            regulation_version=row['regulation_version'])

    def create_importer_year_dataset(self, dataset: ImporterYearDataset) -> ImporterYearDataset:
        if dataset.status is not DatasetStatus.DRAFT:
            raise ValueError('Yeni importer year dataset DRAFT olarak oluşturulmalıdır.')
        with self._write_transaction():
            if self.get_importer(dataset.tenant_id, dataset.importer_id) is None:
                raise RegulatoryIsolationError('Importer dataset tenant içinde bulunamadı.')
            now = self._now()
            stored = replace(dataset, created_at=now, updated_at=now, revision=1)
            try:
                with self._authorized_dataset_write():
                    self.connection.execute(
                        "INSERT INTO importer_year_datasets(dataset_id,tenant_id,importer_id,calendar_year,status,created_at,updated_at,revision,regulation_version) VALUES (?,?,?,?,?,?,?,?,?)",
                        (stored.dataset_id, stored.tenant_id, stored.importer_id, stored.calendar_year, stored.status.value,
                         stored.created_at, stored.updated_at, stored.revision, stored.regulation_version),
                    )
            except sqlite3.IntegrityError as exc:
                raise ValueError('Mükerrer importer year dataset kimliği veya dataset identity.') from exc
            self._append_audit(stored.tenant_id, 'IMPORTER_YEAR_DATASET', stored.dataset_id, 'IMPORTER_YEAR_DATASET_CREATED', stored.regulation_version, {
                'importer_id': stored.importer_id, 'calendar_year': stored.calendar_year, 'status': stored.status.value, 'revision': stored.revision,
            })
            return stored

    def get_importer_year_dataset(self, tenant_id: str, dataset_id: str) -> ImporterYearDataset | None:
        row = self.connection.execute(
            "SELECT * FROM importer_year_datasets WHERE tenant_id=? AND dataset_id=?", (tenant_id, dataset_id)
        ).fetchone()
        return self._dataset_from_row(row) if row else None

    def transition_importer_year_dataset(self, tenant_id: str, dataset_id: str, target_status: DatasetStatus) -> ImporterYearDataset:
        if not isinstance(target_status, DatasetStatus):
            raise ValueError('Dataset status geçersiz.')
        transitions = {
            DatasetStatus.DRAFT: {DatasetStatus.IN_PROGRESS},
            DatasetStatus.IN_PROGRESS: {DatasetStatus.RECONCILIATION_PENDING},
            DatasetStatus.RECONCILIATION_PENDING: {DatasetStatus.COMPLETE},
            DatasetStatus.COMPLETE: {DatasetStatus.REOPENED},
            DatasetStatus.REOPENED: {DatasetStatus.IN_PROGRESS},
        }
        with self._write_transaction():
            row = self.connection.execute(
                "SELECT * FROM importer_year_datasets WHERE tenant_id=? AND dataset_id=?", (tenant_id, dataset_id)
            ).fetchone()
            if row is None:
                raise RegulatoryIsolationError('Importer year dataset tenant içinde bulunamadı.')
            current = self._dataset_from_row(row)
            if target_status not in transitions[current.status]:
                raise ValueError(f'Geçersiz dataset status geçişi: {current.status.value} -> {target_status.value}')
            updated = replace(current, status=target_status, updated_at=self._now(), revision=current.revision + 1)
            with self._authorized_dataset_write():
                self.connection.execute(
                    "UPDATE importer_year_datasets SET status=?, updated_at=?, revision=? WHERE tenant_id=? AND dataset_id=?",
                    (updated.status.value, updated.updated_at, updated.revision, tenant_id, dataset_id),
                )
            self._append_audit(tenant_id, 'IMPORTER_YEAR_DATASET', dataset_id, 'IMPORTER_YEAR_DATASET_STATUS_CHANGED', updated.regulation_version, {
                'from_status': current.status.value, 'to_status': updated.status.value, 'revision': updated.revision,
            })
            return updated

    def list_audit_events(self, tenant_id: str) -> list[sqlite3.Row]:
        return self.connection.execute("SELECT * FROM regulatory_audit WHERE tenant_id=? ORDER BY audit_event_id", (tenant_id,)).fetchall()

    def verify_audit_chain(self, tenant_id: str) -> bool:
        previous = ''
        for row in self.list_audit_events(tenant_id):
            if row['previous_event_hash'] != previous:
                return False
            canonical = json.dumps({
                'tenant_id': row['tenant_id'], 'entity_type': row['entity_type'], 'entity_id': row['entity_id'],
                'event_type': row['event_type'], 'event_timestamp': row['event_timestamp'], 'actor_id': row['actor_id'],
                'regulation_version': row['regulation_version'], 'event_payload': row['event_payload'],
                'previous_event_hash': row['previous_event_hash'],
            }, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
            if hashlib.sha256(canonical.encode()).hexdigest() != row['event_hash']:
                return False
            previous = row['event_hash']
        return True


SQLiteRepository = SQLiteRegulatoryRepository
