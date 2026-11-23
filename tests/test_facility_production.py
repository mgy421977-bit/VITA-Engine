import math
import unittest

from core.repository.sqlite import SQLiteRepository
from core.repository.interfaces import TenantIsolationError
from core.tenancy.models import CompanyAccess, Tenant, TenantMembership, User
from company.models import Company
from facility.models import Facility
from production.models import ProductionLine, Product, Process, ProductionRoute, ProductionRouteStep, ReportingPeriod, ProductionRecord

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
        with self.assertRaises(Exception): self.r.save_route('t',ProductionRoute('t','c','other','l','r','R','R'))
    def test_tenant_boundary(self):
        with self.assertRaises(TenantIsolationError): self.r.save_facility('other',Facility('t','c','f','F','TR'))

if __name__ == '__main__': unittest.main()
