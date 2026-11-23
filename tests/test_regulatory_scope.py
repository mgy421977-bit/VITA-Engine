import unittest
from regulatory.catalog import iron_steel_rules, REGULATION
from regulatory.models import *
from regulatory.services import *

class RegulatoryTest(unittest.TestCase):
 def setUp(self):
  self.repo=InMemoryRegulatoryRepository(); [self.repo.add_scope_rule(x) for x in iron_steel_rules('t')]
  self.scope=CNProductScopeService(self.repo); self.imp=EUImporterObligationService(self.repo)
 def test_cn_scope_levels_exceptions_and_missing(self):
  self.assertEqual(self.scope.assess('t','26011200','2026-01-01',REGULATION).decision,ScopeDecision.COVERED)
  self.assertEqual(self.scope.assess('t','7204','2026-01-01',REGULATION).decision,ScopeDecision.EXCLUDED)
  self.assertEqual(self.scope.assess('t','7202','2026-01-01',REGULATION).decision,ScopeDecision.COVERED)
  for code in ('72022000','72023000','72025000','72027000','72028000','72029100','72029200','72029300','72029900'):
   self.assertEqual(self.scope.assess('t',code,'2026-01-01',REGULATION,'ferro-alloy').decision,ScopeDecision.EXCLUDED)
  for code in ('7301','7302','730300','7304','7305','7306','7307','7308','730900','7310','731100','7318','7326'):
   self.assertEqual(self.scope.assess('t',code,'2026-01-01',REGULATION).decision,ScopeDecision.COVERED)
  self.assertEqual(self.scope.assess('t','7399','2026-01-01',REGULATION).decision,ScopeDecision.NOT_LISTED)
  self.assertEqual(self.scope.assess('t',None,'2026-01-01',REGULATION).decision,ScopeDecision.INSUFFICIENT_CODE)
  self.assertEqual(self.scope.assess('t','123','2026-01-01',REGULATION).decision,ScopeDecision.INSUFFICIENT_CODE)
  self.assertEqual(self.scope.assess('t','ABC7204','2026-01-01',REGULATION).decision,ScopeDecision.INSUFFICIENT_CODE)
  self.assertEqual(self.scope.assess('t','7204','not-a-date',REGULATION).decision,ScopeDecision.INSUFFICIENT_CODE)
 def test_tenant_catalog_isolation(self):
  self.assertEqual(self.scope.assess('other','7204','2026-01-01',REGULATION).decision,ScopeDecision.NOT_LISTED)
 def test_importer_threshold_is_cumulative_by_importer_and_year(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE',ImporterRole.IMPORTER))
  for n,cn,m in [('a','7201',30),('b','26011200',20)]: self.repo.add_import('t',ImportTransaction(n,'i',2026,cn,m,'t',ScopeDecision.COVERED,'iron_and_steel'))
  self.assertEqual(self.imp.assess('t','i',2026,REGULATION).decision,ObligationDecision.BELOW_THRESHOLD)
  self.repo.add_import('t',ImportTransaction('c','i',2026,'7201',0.01,'t',ScopeDecision.COVERED,'iron_and_steel'))
  self.assertEqual(self.imp.assess('t','i',2026,REGULATION).decision,ObligationDecision.ABOVE_THRESHOLD)
 def test_importers_years_suppliers_and_energy_hydrogen_are_separate(self):
  self.repo.save_importer('t',ImporterIdentity('i2','Other','DE',ImporterRole.INDIRECT_CUSTOMS_REPRESENTATIVE))
  self.repo.add_import('t',ImportTransaction('x','i2',2026,'7201',50,'t',ScopeDecision.COVERED,'electricity'))
  self.assertEqual(self.imp.assess('t','i2',2026,REGULATION).decision,ObligationDecision.BELOW_THRESHOLD)
  self.assertEqual(self.imp.assess('t','i2',2027,REGULATION).cumulative_mass,0)
 def test_importer_missing_identity_is_insufficient(self):
  self.assertEqual(self.imp.assess('t','missing',2026,REGULATION).decision,ObligationDecision.INSUFFICIENT_DATA)
 def test_invalid_mass_rejected(self):
  with self.assertRaises(ValueError): ImportTransaction('x','i',2026,'7201',-1,'t',ScopeDecision.COVERED,'iron_and_steel')

 def test_mass_units_and_uncertain_scope_fail_closed(self):
  self.repo.save_importer('t',ImporterIdentity('kg','Kg importer','DE'))
  self.repo.add_import('t',ImportTransaction('kg1','kg',2026,'7201',50000,'kg',ScopeDecision.COVERED,'iron_and_steel'))
  self.assertEqual(self.imp.assess('t','kg',2026,REGULATION).decision,ObligationDecision.BELOW_THRESHOLD)
  self.repo.save_importer('t',ImporterIdentity('u3','Uncertain','DE'))
  self.repo.add_import('t',ImportTransaction('u1','u3',2026,'7201',10,'tonne',ScopeDecision.NOT_LISTED,'iron_and_steel'))
  self.assertEqual(self.imp.assess('t','u3',2026,REGULATION).decision,ObligationDecision.INSUFFICIENT_DATA)

 def test_customs_representative_is_separate_from_importer(self):
  self.repo.save_importer('t',ImporterIdentity('real','Real importer','DE'))
  self.repo.save_representative('t',CustomsRepresentative('rep','Representative','DE','real'))
  self.repo.add_import('t',ImportTransaction('tx','real',2026,'7201',1,'t',ScopeDecision.COVERED,'iron_and_steel','rep'))
  self.assertEqual(self.imp.assess('t','real',2026,REGULATION).cumulative_mass,1)

 def test_duplicate_rule_is_rejected(self):
  with self.assertRaises(ValueError): self.repo.add_scope_rule(iron_steel_rules('t')[0])

if __name__=='__main__': unittest.main()
