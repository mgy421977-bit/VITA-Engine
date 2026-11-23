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
  self.assertEqual(self.scope.assess('t','7202','2026-01-01',REGULATION).decision,ScopeDecision.AMBIGUOUS)
  self.assertEqual(self.scope.assess('t','7202','2026-01-01',REGULATION,'ferro-manganese').decision,ScopeDecision.COVERED)
  self.assertEqual(self.scope.assess('t','7301','2026-01-01',REGULATION).decision,ScopeDecision.COVERED)
  self.assertEqual(self.scope.assess('t','7399','2026-01-01',REGULATION).decision,ScopeDecision.NOT_LISTED)
  self.assertEqual(self.scope.assess('t',None,'2026-01-01',REGULATION).decision,ScopeDecision.INSUFFICIENT_CODE)
  self.assertEqual(self.scope.assess('t','123','2026-01-01',REGULATION).decision,ScopeDecision.INSUFFICIENT_CODE)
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

if __name__=='__main__': unittest.main()
