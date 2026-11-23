import json
import math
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
        self.repo.save_tenant(Tenant("tenant-suspended", "Askıdaki Tenant", "suspended"))
        self.repo.save_user(User("user-admin", "admin@example.com", "Tenant Admin"))
        self.repo.save_user(User("user-consultant", "consultant@example.com", "Danışman"))
        self.repo.save_user(User("user-b", "b@example.com", "Tenant B Kullanıcısı"))
        self.repo.save_user(User("user-inactive", "inactive@example.com", "Pasif Kullanıcı", active=False))
        self.repo.save_user(User("user-suspended", "suspended@example.com", "Askı Tenant Kullanıcısı"))
        self.repo.add_membership(TenantMembership("tenant-a", "user-admin", "tenant_admin"))
        self.repo.add_membership(TenantMembership("tenant-a", "user-consultant", "consultant"))
        self.repo.add_membership(TenantMembership("tenant-b", "user-b", "tenant_admin"))
        self.repo.add_membership(TenantMembership("tenant-a", "user-inactive", "tenant_member"))
        self.repo.add_membership(TenantMembership("tenant-suspended", "user-suspended", "tenant_admin"))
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
        self.assertEqual(progress.blocking_items, ())
        self.assertIn("AB ticari ilişkisi", progress.next_recommended_step)
        self.service.add_trade_relation("tenant-a", "user-admin", CompanyTradeRelation(
            "tenant-a", "company-a", "EU_EXPORTER", "DE", "steel", "7208", 1000, "t", "2026", "unverified"
        ))
        progress = self.service.profile_progress("tenant-a", "user-admin", "company-a")
        self.assertEqual(progress.stage, "TRADE_CONTEXT_COMPLETE")
        self.assertEqual(progress.blocking_items, ())
        self.assertIn("Tesis", progress.next_recommended_step)

    def test_non_eu_trade_does_not_complete_ab_context(self):
        company = Company("tenant-a", "company-a", "Çelik A.Ş.", "TR")
        self.service.create_company("tenant-a", "user-admin", company)
        self.service.add_role("tenant-a", "user-admin", CompanyRole("tenant-a", "company-a", "MANUFACTURER"))
        self.service.add_sector("tenant-a", "user-admin", CompanySector("tenant-a", "company-a", "STEEL", "Demir-çelik"))
        self.service.add_trade_relation("tenant-a", "user-admin", CompanyTradeRelation(
            "tenant-a", "company-a", "DOMESTIC_CUSTOMER", "TR", annual_volume=10
        ))
        progress = self.service.profile_progress("tenant-a", "user-admin", "company-a")
        self.assertEqual(progress.stage, "IDENTITY_MINIMUM_COMPLETE")
        self.assertIn("trade_relations", progress.completed_fields)
        self.assertIn("ab_trade_relation", progress.missing_fields)
        self.assertEqual(progress.blocking_items, ())

    def test_consultant_requires_explicit_company_access(self):
        self.service.create_company("tenant-a", "user-admin", Company("tenant-a", "company-a", "Çelik A.Ş.", "TR"))
        with self.assertRaises(TenantIsolationError):
            self.service.profile_progress("tenant-a", "user-consultant", "company-a")
        self.service.grant_company_access("tenant-a", "user-admin", CompanyAccess(
            "tenant-a", "company-a", "user-consultant", "reviewer", "user-admin"
        ))
        self.assertEqual(self.service.profile_progress("tenant-a", "user-consultant", "company-a").company_id, "company-a")

    def test_suspended_tenant_blocks_access_and_atomic_company_creation(self):
        company = Company("tenant-suspended", "company-s", "Askıdaki Firma", "TR")
        with self.assertRaises(TenantIsolationError):
            self.service.create_company("tenant-suspended", "user-suspended", company)
        with self.assertRaises(TenantIsolationError):
            self.repo.get_company("tenant-suspended", "company-s")
        self.assertIsNone(self.repo.get_membership("tenant-suspended", "user-suspended"))

    def test_inactive_user_cannot_create_company_or_read_profile(self):
        company = Company("tenant-a", "company-inactive", "Firma", "TR")
        with self.assertRaises(TenantIsolationError):
            self.service.create_company("tenant-a", "user-inactive", company)
        self.assertIsNone(self.repo.get_company("tenant-a", "company-inactive"))

    def test_company_access_requires_active_target_and_granter_memberships(self):
        self.service.create_company("tenant-a", "user-admin", Company("tenant-a", "company-a", "Çelik A.Ş.", "TR"))
        with self.assertRaises(TenantIsolationError):
            self.repo.grant_access("tenant-a", CompanyAccess(
                "tenant-a", "company-a", "user-inactive", "reviewer", "user-admin"
            ))
        with self.assertRaises(TenantIsolationError):
            self.repo.grant_access("tenant-a", CompanyAccess(
                "tenant-a", "company-a", "user-consultant", "reviewer", "user-inactive"
            ))

    def test_cross_tenant_access_is_rejected(self):
        self.service.create_company("tenant-a", "user-admin", Company("tenant-a", "company-a", "Çelik A.Ş.", "TR"))
        with self.assertRaises(TenantIsolationError):
            self.service.profile_progress("tenant-b", "user-b", "company-a")
        with self.assertRaises(TenantIsolationError):
            self.service.grant_company_access("tenant-b", "user-b", CompanyAccess(
                "tenant-b", "company-a", "user-b", "read_only", "user-b"
            ))

    def test_invalid_annual_volume_is_rejected_and_relation_ids_are_distinct(self):
        for value in (True, "100", [], float("nan"), float("inf"), -1):
            with self.assertRaises(ValueError):
                CompanyTradeRelation("tenant-a", "company-a", "EU_EXPORTER", annual_volume=value)
        first = CompanyTradeRelation("tenant-a", "company-a", "EU_EXPORTER", annual_volume=1)
        second = CompanyTradeRelation("tenant-a", "company-a", "EU_EXPORTER", annual_volume=1)
        self.assertNotEqual(first.relation_id, second.relation_id)

    def test_trade_relation_is_stored_atomically_with_stable_identity(self):
        self.service.create_company("tenant-a", "user-admin", Company("tenant-a", "company-a", "Çelik A.Ş.", "TR"))
        relation = CompanyTradeRelation("tenant-a", "company-a", "EU_EXPORTER", annual_volume=10)
        self.service.add_trade_relation("tenant-a", "user-admin", relation)
        self.assertEqual(self.repo.count_profile_items("tenant-a", "company-a")["ab_trade_relations"], 1)


class InputSnapshotTests(unittest.TestCase):
    def make_snapshot(self):
        return InputSnapshot.create(
            "run-1", "tenant-a", {"energy": [{"value": 10}], "product": "P1"},
            rules_catalog_version="rules-1", methodology_version="method-1",
            cn_catalog_version="cn-1", factor_catalog_version="factor-1",
        )

    def test_snapshot_stores_canonical_envelope_and_versions(self):
        snapshot = self.make_snapshot()
        self.assertEqual(snapshot.content(), {"energy": [{"value": 10}], "product": "P1"})
        self.assertTrue(snapshot.verify_integrity())
        envelope = json.loads(snapshot.content_json)
        self.assertEqual(envelope["tenant_id"], "tenant-a")
        self.assertEqual(envelope["calculation_run_id"], "run-1")
        self.assertEqual(envelope["methodology_version"], "method-1")

    def test_snapshot_metadata_mutation_breaks_integrity(self):
        snapshot = self.make_snapshot()
        object.__setattr__(snapshot, "methodology_version", "method-2")
        self.assertFalse(snapshot.verify_integrity())
        with self.assertRaises(ValueError):
            snapshot.content()

    def test_snapshot_content_mutation_breaks_integrity(self):
        snapshot = self.make_snapshot()
        object.__setattr__(snapshot, "content_json", '{"value":2}')
        self.assertFalse(snapshot.verify_integrity())
        with self.assertRaises(ValueError):
            snapshot.content()

    def test_invalid_numeric_json_values_are_rejected(self):
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(ValueError):
                InputSnapshot.create(
                    "run-1", "tenant-a", {"value": value},
                    rules_catalog_version="r", methodology_version="m",
                    cn_catalog_version="c", factor_catalog_version="f",
                )


if __name__ == "__main__":
    unittest.main()
