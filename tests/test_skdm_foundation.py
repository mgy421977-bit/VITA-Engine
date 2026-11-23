import json
import unittest

from company.models import Company, CompanyRole, CompanySector, CompanyTradeRelation
from company.profile_service import CompanyProfileService
from core.calculation import InputSnapshot
from core.repository import SQLiteRepository, TenantIsolationError
from core.tenancy import CompanyAccess, Tenant, TenantMembership, User


class FoundationTestCase(unittest.TestCase):
    def setUp(self):
        self.repo = SQLiteRepository()
        self.repo.save_tenant(Tenant("tenant-a", "Danışmanlık A"))
        self.repo.save_tenant(Tenant("tenant-b", "Firma B"))
        self.repo.save_user(User("user-admin", "admin@example.com", "Tenant Admin"))
        self.repo.save_user(User("user-consultant", "consultant@example.com", "Danışman"))
        self.repo.save_user(User("user-b", "b@example.com", "Tenant B Kullanıcısı"))
        self.repo.add_membership(TenantMembership("tenant-a", "user-admin", "tenant_admin"))
        self.repo.add_membership(TenantMembership("tenant-a", "user-consultant", "consultant"))
        self.repo.add_membership(TenantMembership("tenant-b", "user-b", "tenant_admin"))
        self.service = CompanyProfileService(self.repo)

    def tearDown(self):
        self.repo.close()

    def test_company_is_owned_by_tenant_and_creator_gets_explicit_access(self):
        company = Company("tenant-a", "company-a", "Çelik A.Ş.", "TR")
        self.service.create_company("tenant-a", "user-admin", company)
        self.assertEqual(self.repo.get_company("tenant-a", "company-a"), company)
        access = self.repo.get_access("tenant-a", "company-a", "user-admin")
        self.assertIsNotNone(access)
        self.assertEqual(access.role, "company_admin")
        self.assertIsNone(self.repo.get_company("tenant-b", "company-a"))

    def test_multi_role_multi_sector_and_progressive_profile(self):
        company = Company("tenant-a", "company-a", "Çelik A.Ş.", "TR")
        self.service.create_company("tenant-a", "user-admin", company)
        self.service.add_role("tenant-a", "user-admin", CompanyRole("tenant-a", "company-a", "MANUFACTURER"))
        self.service.add_role("tenant-a", "user-admin", CompanyRole("tenant-a", "company-a", "EXPORTER"))
        self.service.add_sector("tenant-a", "user-admin", CompanySector("tenant-a", "company-a", "STEEL", "Demir-çelik", True))
        self.service.add_sector("tenant-a", "user-admin", CompanySector("tenant-a", "company-a", "ENERGY", "Enerji", False))
        progress = self.service.profile_progress("tenant-a", "user-admin", "company-a")
        self.assertEqual(progress.stage, "IDENTITY_MINIMUM_COMPLETE")
        self.assertIn("ab_trade_relation", progress.missing_fields)
        self.service.add_trade_relation("tenant-a", "user-admin", CompanyTradeRelation(
            "tenant-a", "company-a", "EU_EXPORTER", "DE", "steel", "7208", 1000, "t", "2026", "unverified"
        ))
        progress = self.service.profile_progress("tenant-a", "user-admin", "company-a")
        self.assertEqual(progress.stage, "TRADE_CONTEXT_COMPLETE")
        self.assertIn("facilities", progress.blocking_items)

    def test_consultant_requires_explicit_company_access(self):
        self.service.create_company("tenant-a", "user-admin", Company("tenant-a", "company-a", "Çelik A.Ş.", "TR"))
        with self.assertRaises(TenantIsolationError):
            self.service.profile_progress("tenant-a", "user-consultant", "company-a")
        self.service.grant_company_access("tenant-a", "user-admin", CompanyAccess(
            "tenant-a", "company-a", "user-consultant", "reviewer", "user-admin"
        ))
        self.assertEqual(self.service.profile_progress("tenant-a", "user-consultant", "company-a").company_id, "company-a")

    def test_cross_tenant_access_is_rejected(self):
        self.service.create_company("tenant-a", "user-admin", Company("tenant-a", "company-a", "Çelik A.Ş.", "TR"))
        with self.assertRaises(TenantIsolationError):
            self.service.profile_progress("tenant-b", "user-b", "company-a")
        with self.assertRaises(TenantIsolationError):
            self.service.grant_company_access("tenant-b", "user-b", CompanyAccess(
                "tenant-b", "company-a", "user-b", "read_only", "user-b"
            ))


class InputSnapshotTests(unittest.TestCase):
    def test_snapshot_stores_real_content_and_catalog_versions(self):
        snapshot = InputSnapshot.create(
            "run-1", "tenant-a", {"energy": [{"value": 10}], "product": "P1"},
            rules_catalog_version="rules-1", methodology_version="method-1",
            cn_catalog_version="cn-1", factor_catalog_version="factor-1",
        )
        self.assertEqual(snapshot.content(), {"energy": [{"value": 10}], "product": "P1"})
        self.assertTrue(snapshot.verify_integrity())
        self.assertEqual(json.loads(snapshot.content_json)["product"], "P1")
        self.assertEqual(snapshot.methodology_version, "method-1")

    def test_snapshot_integrity_detects_content_mutation(self):
        snapshot = InputSnapshot.create(
            "run-1", "tenant-a", {"value": 1},
            rules_catalog_version="r", methodology_version="m",
            cn_catalog_version="c", factor_catalog_version="f",
        )
        object.__setattr__(snapshot, "content_json", '{"value":2}')
        self.assertFalse(snapshot.verify_integrity())


if __name__ == "__main__":
    unittest.main()
