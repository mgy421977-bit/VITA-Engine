import math
import os
import sqlite3
import tempfile
import unittest

from core.repository.sqlite import SQLiteRepository
from core.repository.interfaces import TenantIsolationError
from core.tenancy.models import CompanyAccess, Tenant, TenantMembership, User
from company.models import Company
from facility.models import Facility
from production.models import ProductionLine, Product, Process, ProductionRoute, ProductionRouteStep, ReportingPeriod, ProductionRecord
from production.service import ProductionService

class FacilityProductionTest(unittest.TestCase):
    def setUp(self):
        self.r=SQLiteRepository(); self.r.save_tenant(Tenant('t','Tenant')); self.r.save_user(User('u','u@x','User')); self.r.add_membership(TenantMembership('t','u','tenant_admin')); self.r.create_company_with_access('t',Company('t','c','Company','TR'),CompanyAccess('t','c','u','company_admin','u'))
    def test_multiple_facilities_lines_and_product(self):
        for fid in ('f1','f2'): self.r.save_facility('t',Facility('t','c',fid,fid,'TR'))
        self.r.save_production_line('t',ProductionLine('t','c','f1','l1','Line 1','L1','steel'))
        self.r.save_production_line('t',ProductionLine('t','c','f2','l2','Line 2','L2','steel'))
        self.r.save_product('t',Product('t','c','p','Product','P','steel','t'))
        self.assertEqual(self.r.get_production_line('t','c','f1','l1').facility_id,'f1')
        self.assertEqual(self.r.get_product('t','c','p').product_id,'p')
    def test_valid_record_and_zero_is_explicitly_accepted(self):
        self.r.save_facility('t',Facility('t','c','f','F','TR')); self.r.save_production_line('t',ProductionLine('t','c','f','l','L','L','steel')); self.r.save_product('t',Product('t','c','p','P','P','steel','t')); self.r.save_process('t',Process('t','c','pr','PR','Process','steel')); self.r.save_route('t',ProductionRoute('t','c','f','l','r','R','R')); self.r.save_reporting_period('t',ReportingPeriod('t','c','rp','2025','2025-01-01','2025-12-31'))
        self.r.save_production_record('t',ProductionRecord('t','c','f','l','p','r','rp','rec',0,'t'))
    def test_invalid_quantities_and_dates(self):
        for value in (-1, math.nan, math.inf, 'x'):
            with self.assertRaises(ValueError): ProductionRecord('t','c','f','l','p','r','rp','rec',value,'t')
        with self.assertRaises(ValueError): ReportingPeriod('t','c','rp','bad','2025-12-31','2025-01-01')
    def test_composite_foreign_key_rejects_other_facility_line(self):
        self.r.save_facility('t',Facility('t','c','f','F','TR')); self.r.save_production_line('t',ProductionLine('t','c','f','l','L','L','steel'))
        with self.assertRaises(sqlite3.IntegrityError): self.r.save_route('t',ProductionRoute('t','c','other','l','r','R','R'))
    def test_tenant_boundary(self):
        with self.assertRaises(TenantIsolationError): self.r.save_facility('other',Facility('t','c','f','F','TR'))

    def _context(self):
        self.r.save_facility('t',Facility('t','c','f','F','TR'))
        self.r.save_production_line('t',ProductionLine('t','c','f','l','L','L','steel'))
        self.r.save_product('t',Product('t','c','p','P','P','steel','t'))
        self.r.save_route('t',ProductionRoute('t','c','f','l','r','R','R'))
        self.r.save_reporting_period('t',ReportingPeriod('t','c','rp','2025','2025-01-01','2025-12-31'))

    def test_service_accepts_period_boundaries_and_rejects_outside_dates(self):
        self._context(); service=ProductionService(self.r)
        service.add_record('t','u',ProductionRecord('t','c','f','l','p','r','rp','ok',1,'t','2025-01-01','2025-12-31'))
        with self.assertRaises(ValueError): service.add_record('t','u',ProductionRecord('t','c','f','l','p','r','rp','bad',1,'t','2024-12-31'))

    def test_repository_rejects_overlapping_period_atomically(self):
        self.r.save_reporting_period('t',ReportingPeriod('t','c','a','A','2025-01-01','2025-06-30'))
        with self.assertRaises(ValueError): self.r.save_reporting_period('t',ReportingPeriod('t','c','b','B','2025-06-30','2025-12-31'))
        self.assertIsNone(self.r.get_reporting_period('t','c','b'))

    def test_direct_repository_composite_route_fk_rejects_wrong_line(self):
        self.r.save_facility('t',Facility('t','c','f1','F1','TR')); self.r.save_facility('t',Facility('t','c','f2','F2','TR'))
        self.r.save_production_line('t',ProductionLine('t','c','f1','l1','L1','L1','steel')); self.r.save_production_line('t',ProductionLine('t','c','f2','l2','L2','L2','steel'))
        self.r.save_product('t',Product('t','c','p','P','P','steel','t')); self.r.save_route('t',ProductionRoute('t','c','f1','l1','r','R','R')); self.r.save_reporting_period('t',ReportingPeriod('t','c','rp','P','2025-01-01','2025-12-31'))
        with self.assertRaises(sqlite3.IntegrityError): self.r.save_production_record('t',ProductionRecord('t','c','f2','l2','p','r','rp','x',1,'t'))

    def test_different_companies_cannot_share_production_dependencies(self):
        self.r.save_user(User('u2','u2@x','User 2')); self.r.add_membership(TenantMembership('t','u2','tenant_member'))
        self.r.create_company_with_access('t',Company('t','c2','Company 2','TR'),CompanyAccess('t','c2','u','company_admin','u'))
        self.r.save_product('t',Product('t','c','p','P','P','steel','t'))
        with self.assertRaises(sqlite3.IntegrityError): self.r.save_production_record('t',ProductionRecord('t','c2','f','l','p','r','rp','cross',1,'t'))
        self.assertIsNone(self.r.get_product('t','c2','p'))

    def test_unauthorized_user_cannot_write_and_suspended_tenant_cannot_add_step(self):
        self.r.save_user(User('u2','u2@x','User 2')); self.r.add_membership(TenantMembership('t','u2','tenant_member'))
        service=ProductionService(self.r)
        with self.assertRaises(TenantIsolationError): service.add_product('t','u2',Product('t','c','blocked','B','B','steel','t'))
        self._context(); self.r.save_process('t',Process('t','c','pr','PR','Process','steel')); self.r.save_route_step('t',ProductionRouteStep('t','c','r','pr',1))
        self.r.connection.execute("UPDATE tenants SET status='suspended' WHERE tenant_id='t'"); self.r.connection.commit()
        with self.assertRaises(TenantIsolationError): self.r.save_route_step('t',ProductionRouteStep('t','c','r','pr2',2))

    def test_non_overlapping_periods_and_different_company_periods_are_allowed(self):
        self.r.save_reporting_period('t',ReportingPeriod('t','c','a','A','2025-01-01','2025-06-30'))
        self.r.save_reporting_period('t',ReportingPeriod('t','c','b','B','2025-07-01','2025-12-31'))
        self.r.create_company_with_access('t',Company('t','c2','Company 2','TR'),CompanyAccess('t','c2','u','company_admin','u'))
        self.r.save_reporting_period('t',ReportingPeriod('t','c2','a','A','2025-01-01','2025-12-31'))
        self.assertEqual(len(self.r.list_reporting_periods('t','c')),2)
        self.assertEqual(len(self.r.list_reporting_periods('t','c2')),1)

    def test_end_date_alone_is_checked_against_period(self):
        self._context(); service=ProductionService(self.r)
        with self.assertRaises(ValueError): service.add_record('t','u',ProductionRecord('t','c','f','l','p','r','rp','bad-end',1,'t',None,'2026-01-01'))

    def test_concurrent_file_connections_cannot_write_during_immediate_lock(self):
        handle, path = tempfile.mkstemp(suffix='.sqlite3'); os.close(handle)
        first = second = None
        try:
            first = SQLiteRepository(path)
            first.save_tenant(Tenant('t','Tenant')); first.save_user(User('u','file@x','File User')); first.add_membership(TenantMembership('t','u','tenant_admin'))
            first.create_company_with_access('t',Company('t','c','Company','TR'),CompanyAccess('t','c','u','company_admin','u'))
            second = SQLiteRepository(path); second.connection.execute('PRAGMA busy_timeout=100')
            first.connection.execute('BEGIN IMMEDIATE')
            with self.assertRaises(sqlite3.OperationalError):
                second.save_reporting_period('t',ReportingPeriod('t','c','locked','Locked','2026-01-01','2026-12-31'))
            first.connection.rollback()
            self.assertIsNone(second.get_reporting_period('t','c','locked'))
            second.save_reporting_period('t',ReportingPeriod('t','c','after','After','2026-01-01','2026-12-31'))
            self.assertIsNotNone(first.get_reporting_period('t','c','after'))
        finally:
            if first: first.close()
            if second: second.close()
            os.unlink(path)

    def test_same_product_can_be_recorded_at_multiple_facilities_and_periods(self):
        self._context()
        self.r.save_facility('t',Facility('t','c','f2','F2','TR'))
        self.r.save_production_line('t',ProductionLine('t','c','f2','l2','L2','L2','steel'))
        self.r.save_route('t',ProductionRoute('t','c','f2','l2','r2','R2','R2'))
        self.r.save_reporting_period('t',ReportingPeriod('t','c','rp2','2026','2026-01-01','2026-12-31'))
        service=ProductionService(self.r)
        service.add_record('t','u',ProductionRecord('t','c','f','l','p','r','rp','one',10,'t','2025-06-01'))
        service.add_record('t','u',ProductionRecord('t','c','f2','l2','p','r2','rp2','two',20,'t','2026-06-01'))
        self.assertEqual(self.r.connection.execute("SELECT COUNT(*) AS c FROM production_records WHERE tenant_id='t' AND company_id='c'").fetchone()['c'],2)
        self.assertEqual(self.r.get_product('t','c','p').product_id,'p')


    def _company_two_context(self):
        self.r.create_company_with_access('t',Company('t','c2','Company 2','TR'),CompanyAccess('t','c2','u','company_admin','u'))
        self.r.save_facility('t',Facility('t','c2','f2','F2','TR'))
        self.r.save_production_line('t',ProductionLine('t','c2','f2','l2','L2','L2','steel'))
        self.r.save_product('t',Product('t','c2','p2','P2','P2','steel','t'))
        self.r.save_process('t',Process('t','c2','pr2','PR2','Process 2','steel'))
        self.r.save_route('t',ProductionRoute('t','c2','f2','l2','r2','R2','R2'))
        self.r.save_reporting_period('t',ReportingPeriod('t','c2','rp2','2025','2025-01-01','2025-12-31'))

    def test_company_two_cannot_use_company_one_product_when_other_dependencies_are_valid(self):
        self._context()
        self._company_two_context()
        record = ProductionRecord('t','c2','f2','l2','p','r2','rp2','bad-product',1,'t')
        with self.assertRaises(sqlite3.IntegrityError):
            self.r.save_production_record('t',record)
        count = self.r.connection.execute("SELECT COUNT(*) AS c FROM production_records WHERE tenant_id='t' AND company_id='c2'").fetchone()['c']
        self.assertEqual(count,0)

    def test_company_two_cannot_use_company_one_route_when_other_dependencies_are_valid(self):
        self._context()
        self._company_two_context()
        record = ProductionRecord('t','c2','f2','l2','p2','r','rp2','bad-route',1,'t')
        with self.assertRaises(sqlite3.IntegrityError):
            self.r.save_production_record('t',record)
        count = self.r.connection.execute("SELECT COUNT(*) AS c FROM production_records WHERE tenant_id='t' AND company_id='c2'").fetchone()['c']
        self.assertEqual(count,0)

    def test_company_two_cannot_use_company_one_reporting_period_when_other_dependencies_are_valid(self):
        self._context()
        self._company_two_context()
        record = ProductionRecord('t','c2','f2','l2','p2','r2','rp','bad-period',1,'t')
        with self.assertRaises(sqlite3.IntegrityError):
            self.r.save_production_record('t',record)
        count = self.r.connection.execute("SELECT COUNT(*) AS c FROM production_records WHERE tenant_id='t' AND company_id='c2'").fetchone()['c']
        self.assertEqual(count,0)

if __name__ == '__main__': unittest.main()
