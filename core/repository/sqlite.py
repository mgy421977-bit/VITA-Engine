"""Tenant-safe SQLite repository adapter for the foundation slice."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from company.models import Company, CompanyModuleNeed, CompanyRole, CompanySector, CompanyTradeRelation
from core.repository.interfaces import TenantIsolationError
from core.tenancy.models import CompanyAccess, Tenant, TenantMembership, User


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS tenants (
    tenant_id TEXT PRIMARY KEY, name TEXT NOT NULL, status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL,
    active INTEGER NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tenant_memberships (
    tenant_id TEXT NOT NULL, user_id TEXT NOT NULL, role TEXT NOT NULL,
    active INTEGER NOT NULL, created_at TEXT NOT NULL,
    PRIMARY KEY (tenant_id, user_id),
    FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
CREATE TABLE IF NOT EXISTS companies (
    tenant_id TEXT NOT NULL, company_id TEXT NOT NULL, legal_name TEXT NOT NULL,
    country TEXT NOT NULL, trade_name TEXT, tax_or_registry_id TEXT,
    active INTEGER NOT NULL, profile_version INTEGER NOT NULL,
    PRIMARY KEY (tenant_id, company_id),
    FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id)
);
CREATE TABLE IF NOT EXISTS company_roles (
    tenant_id TEXT NOT NULL, company_id TEXT NOT NULL, role_code TEXT NOT NULL,
    valid_from TEXT, valid_to TEXT, source TEXT NOT NULL, status TEXT NOT NULL,
    PRIMARY KEY (tenant_id, company_id, role_code),
    FOREIGN KEY (tenant_id, company_id) REFERENCES companies(tenant_id, company_id)
);
CREATE TABLE IF NOT EXISTS company_sectors (
    tenant_id TEXT NOT NULL, company_id TEXT NOT NULL, sector_code TEXT NOT NULL,
    sector_name TEXT NOT NULL, is_primary INTEGER NOT NULL, valid_from TEXT, valid_to TEXT,
    PRIMARY KEY (tenant_id, company_id, sector_code),
    FOREIGN KEY (tenant_id, company_id) REFERENCES companies(tenant_id, company_id)
);
CREATE TABLE IF NOT EXISTS company_trade_relations (
    tenant_id TEXT NOT NULL, company_id TEXT NOT NULL, relation_id TEXT NOT NULL,
    relation_type TEXT NOT NULL, counterparty_country TEXT, product_group TEXT, cn_code TEXT,
    annual_volume REAL, currency TEXT, reporting_period TEXT, verification_status TEXT NOT NULL,
    PRIMARY KEY (tenant_id, company_id, relation_id),
    FOREIGN KEY (tenant_id, company_id) REFERENCES companies(tenant_id, company_id)
);
CREATE TABLE IF NOT EXISTS company_module_needs (
    tenant_id TEXT NOT NULL, company_id TEXT NOT NULL, module_code TEXT NOT NULL,
    priority TEXT NOT NULL, status TEXT NOT NULL,
    PRIMARY KEY (tenant_id, company_id, module_code),
    FOREIGN KEY (tenant_id, company_id) REFERENCES companies(tenant_id, company_id)
);
CREATE TABLE IF NOT EXISTS company_access (
    tenant_id TEXT NOT NULL, company_id TEXT NOT NULL, user_id TEXT NOT NULL,
    role TEXT NOT NULL, granted_by TEXT NOT NULL, active INTEGER NOT NULL, created_at TEXT NOT NULL,
    PRIMARY KEY (tenant_id, company_id, user_id),
    FOREIGN KEY (tenant_id, company_id) REFERENCES companies(tenant_id, company_id),
    FOREIGN KEY (tenant_id, user_id) REFERENCES tenant_memberships(tenant_id, user_id)
);
"""


class SQLiteRepository:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(SCHEMA)
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def save_tenant(self, tenant: Tenant) -> None:
        self.connection.execute("INSERT INTO tenants VALUES (?, ?, ?, ?)",
                               (tenant.tenant_id, tenant.name, tenant.status, tenant.created_at))
        self.connection.commit()

    def save_user(self, user: User) -> None:
        self.connection.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?)",
                               (user.user_id, user.email, user.display_name, int(user.active), user.created_at))
        self.connection.commit()

    def add_membership(self, membership: TenantMembership) -> None:
        self._require_tenant(membership.tenant_id)
        self._require_user(membership.user_id)
        self.connection.execute("INSERT INTO tenant_memberships VALUES (?, ?, ?, ?, ?)",
                               (membership.tenant_id, membership.user_id, membership.role,
                                int(membership.active), membership.created_at))
        self.connection.commit()

    def get_membership(self, tenant_id: str, user_id: str) -> TenantMembership | None:
        row = self.connection.execute(
            """SELECT m.* FROM tenant_memberships m
               JOIN tenants t ON t.tenant_id=m.tenant_id
               JOIN users u ON u.user_id=m.user_id
               WHERE m.tenant_id=? AND m.user_id=?
                 AND m.active=1 AND t.status='active' AND u.active=1""",
            (tenant_id, user_id),
        ).fetchone()
        if row is None:
            return None
        return TenantMembership(row["tenant_id"], row["user_id"], row["role"], True, row["created_at"])

    def save_company(self, tenant_id: str, company: Company) -> None:
        self._assert_tenant_match(tenant_id, company.tenant_id)
        self._require_active_tenant(tenant_id)
        self._insert_company(company)
        self.connection.commit()

    def create_company_with_access(self, tenant_id: str, company: Company, access: CompanyAccess) -> None:
        """Insert company and its initial access in one transaction."""
        self._assert_tenant_match(tenant_id, company.tenant_id)
        self._assert_tenant_match(tenant_id, access.tenant_id)
        if access.company_id != company.company_id:
            raise TenantIsolationError("İlk firma erişimi farklı bir firmaya verilemez.")
        self._require_active_tenant(tenant_id)
        self._require_active_membership(tenant_id, access.user_id)
        self._require_active_membership(tenant_id, access.granted_by)
        try:
            self.connection.execute("BEGIN")
            self._insert_company(company)
            self._insert_access(access)
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def get_company(self, tenant_id: str, company_id: str) -> Company | None:
        self._require_active_tenant(tenant_id)
        row = self.connection.execute(
            "SELECT * FROM companies WHERE tenant_id=? AND company_id=?", (tenant_id, company_id)
        ).fetchone()
        if row is None:
            return None
        return Company(row["tenant_id"], row["company_id"], row["legal_name"], row["country"],
                       row["trade_name"], row["tax_or_registry_id"], bool(row["active"]), row["profile_version"])

    def add_role(self, tenant_id: str, role: CompanyRole) -> None:
        self._assert_tenant_match(tenant_id, role.tenant_id)
        self._require_company(tenant_id, role.company_id)
        self.connection.execute("INSERT INTO company_roles VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (tenant_id, role.company_id, role.role_code, role.valid_from, role.valid_to,
                                role.source, role.status))
        self.connection.commit()

    def add_sector(self, tenant_id: str, sector: CompanySector) -> None:
        self._assert_tenant_match(tenant_id, sector.tenant_id)
        self._require_company(tenant_id, sector.company_id)
        self.connection.execute("INSERT INTO company_sectors VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (tenant_id, sector.company_id, sector.sector_code, sector.sector_name,
                                int(sector.is_primary), sector.valid_from, sector.valid_to))
        self.connection.commit()

    def add_trade_relation(self, tenant_id: str, relation: CompanyTradeRelation) -> None:
        self._assert_tenant_match(tenant_id, relation.tenant_id)
        self._require_company(tenant_id, relation.company_id)
        self.connection.execute("INSERT INTO company_trade_relations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                               (tenant_id, relation.company_id, relation.relation_id, relation.relation_type,
                                relation.counterparty_country, relation.product_group, relation.cn_code,
                                relation.annual_volume, relation.currency, relation.reporting_period,
                                relation.verification_status))
        self.connection.commit()

    def add_module_need(self, tenant_id: str, need: CompanyModuleNeed) -> None:
        self._assert_tenant_match(tenant_id, need.tenant_id)
        self._require_company(tenant_id, need.company_id)
        self.connection.execute("INSERT INTO company_module_needs VALUES (?, ?, ?, ?, ?)",
                               (tenant_id, need.company_id, need.module_code, need.priority, need.status))
        self.connection.commit()

    def grant_access(self, tenant_id: str, access: CompanyAccess) -> None:
        self._assert_tenant_match(tenant_id, access.tenant_id)
        self._require_company(tenant_id, access.company_id)
        self._require_active_membership(tenant_id, access.user_id)
        self._require_active_membership(tenant_id, access.granted_by)
        self._insert_access(access)
        self.connection.commit()

    def get_access(self, tenant_id: str, company_id: str, user_id: str) -> CompanyAccess | None:
        self._require_active_tenant(tenant_id)
        row = self.connection.execute(
            """SELECT a.* FROM company_access a
               JOIN tenant_memberships m ON m.tenant_id=a.tenant_id AND m.user_id=a.user_id
               JOIN users u ON u.user_id=a.user_id
               WHERE a.tenant_id=? AND a.company_id=? AND a.user_id=?
                 AND a.active=1 AND m.active=1 AND u.active=1""",
            (tenant_id, company_id, user_id),
        ).fetchone()
        if row is None:
            return None
        return CompanyAccess(row["tenant_id"], row["company_id"], row["user_id"], row["role"],
                             row["granted_by"], True, row["created_at"])

    def count_profile_items(self, tenant_id: str, company_id: str) -> dict[str, int]:
        self._require_company(tenant_id, company_id)
        count = lambda table, where="": self.connection.execute(
            f"SELECT COUNT(*) AS count FROM {table} WHERE tenant_id=? AND company_id=? {where}",
            (tenant_id, company_id),
        ).fetchone()["count"]
        return {
            "roles": count("company_roles", "AND status='active'"),
            "sectors": count("company_sectors"),
            "trade_relations": count("company_trade_relations"),
            "ab_trade_relations": count("company_trade_relations", "AND relation_type IN ('EU_EXPORTER','EU_IMPORTER','EU_CUSTOMER','EU_SUPPLIER')"),
        }

    def _insert_company(self, company: Company) -> None:
        self.connection.execute("INSERT INTO companies VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               (company.tenant_id, company.company_id, company.legal_name, company.country,
                                company.trade_name, company.tax_or_registry_id, int(company.active), company.profile_version))

    def _insert_access(self, access: CompanyAccess) -> None:
        self.connection.execute("INSERT INTO company_access VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (access.tenant_id, access.company_id, access.user_id, access.role,
                                access.granted_by, int(access.active), access.created_at))

    def _require_tenant(self, tenant_id: str) -> None:
        if self.connection.execute("SELECT 1 FROM tenants WHERE tenant_id=?", (tenant_id,)).fetchone() is None:
            raise TenantIsolationError("Tenant bulunamadı.")

    def _require_active_tenant(self, tenant_id: str) -> None:
        row = self.connection.execute("SELECT status FROM tenants WHERE tenant_id=?", (tenant_id,)).fetchone()
        if row is None:
            raise TenantIsolationError("Tenant bulunamadı.")
        if row["status"] != "active":
            raise TenantIsolationError("Tenant askıya alınmış; erişim engellendi.")

    def _require_user(self, user_id: str) -> None:
        if self.connection.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,)).fetchone() is None:
            raise TenantIsolationError("Kullanıcı bulunamadı.")

    def _require_active_membership(self, tenant_id: str, user_id: str) -> None:
        if self.get_membership(tenant_id, user_id) is None:
            raise TenantIsolationError("Kullanıcının aktif tenant üyeliği veya aktif hesabı yok.")

    def _require_company(self, tenant_id: str, company_id: str) -> None:
        if self.get_company(tenant_id, company_id) is None:
            raise TenantIsolationError("Firma bu tenant içinde bulunamadı.")

    @staticmethod
    def _assert_tenant_match(requested: str, embedded: str) -> None:
        if requested != embedded:
            raise TenantIsolationError("İstek tenant_id ile nesnenin tenant_id değeri farklı.")
