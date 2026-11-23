import unittest
from dataclasses import replace
from regulatory.catalog import iron_steel_rules, REGULATION
from regulatory.models import *
from regulatory.services import *

class RegulatoryTest(unittest.TestCase):
 def setUp(self):
  self.repo=InMemoryRegulatoryRepository(); [self.repo.add_scope_rule(x) for x in iron_steel_rules('t')]
  self.scope=CNProductScopeService(self.repo); self.imp=EUImporterObligationService(self.repo)
 def assessment(self,cn,date='2026-01-01',version=REGULATION):
  return self.scope.assess('t',cn,date,version)
 def add_import(self,txid,importer,cn,mass,unit='t',decision=None,assessment=None,rep=None,sector='iron_and_steel',year=2026):
  assessment=assessment or self.assessment(cn)
  decision=decision or assessment.decision
  item=ImportTransaction(txid,importer,year,cn,mass,unit,decision,sector,rep,assessment)
  self.repo.add_import('t',item); return item
 def rule(self,rule_id,cn,level,typ,**kwargs):
  exempt=kwargs.pop('threshold_exempt',False)
  return CNScopeRule(tenant_id='t',scope_rule_id=rule_id,regulation_id='EU-2023/956',regulation_version=kwargs.pop('version',REGULATION),sector=kwargs.pop('sector','other'),cn_code=cn,code_level=level,description=kwargs.pop('description','test rule'),rule_type=typ,description_condition=kwargs.pop('condition',None),greenhouse_gases=('CO2',),effective_from=kwargs.pop('from_date','2026-01-01'),effective_to=kwargs.pop('to_date',None),source_title='Regulation (EU) 2023/956, Annex I',source_url=OFFICIAL_REGULATION_SOURCE if exempt else 'https://example.test',source_article_or_annex='Annex I' if exempt else 'test',publication_date='2023-05-16',retrieved_at='2026-11-23',threshold_exempt=exempt)
 def test_partial_72_and_7202_are_ambiguous(self):
  self.assertEqual(self.assessment('72').decision,ScopeDecision.AMBIGUOUS)
  self.assertEqual(self.assessment('7202').decision,ScopeDecision.AMBIGUOUS)
 def test_explicit_exceptions_are_excluded(self):
  for code in ('72022000','72023000','72025000','72027000','72028000','72029100','72029200','72029300','72029900'):
   self.assertEqual(self.assessment(code).decision,ScopeDecision.EXCLUDED)
 def test_sufficient_non_exception_7202_code_can_be_covered(self):
  self.assertEqual(self.assessment('72021000').decision,ScopeDecision.COVERED)
 def test_chapter_73_catalog(self):
  for code in ('7301','7302','730300','7304','7305','7306','7307','7308','730900','7310','731100','7318','7326'):
   self.assertEqual(self.assessment(code).decision,ScopeDecision.COVERED)
 def test_malformed_cn_and_dates_are_rejected(self):
  for code in ('72  02','72..02','72-02/30','ABC7204'):
   self.assertEqual(self.assessment(code).decision,ScopeDecision.INSUFFICIENT_CODE)
  self.assertEqual(self.assessment('7301','2026-1-1').decision,ScopeDecision.INSUFFICIENT_CODE)
 def test_not_listed_is_not_excluded(self):
  result=self.assessment('7399'); self.assertEqual(result.decision,ScopeDecision.NOT_LISTED); self.assertIn('katalog',result.reason)
 def test_tenant_catalog_isolation(self):
  self.assertEqual(self.scope.assess('other','7204','2026-01-01',REGULATION).decision,ScopeDecision.NOT_LISTED)
 def test_importer_role_cannot_be_indirect_representative(self):
  with self.assertRaises(ValueError): ImporterIdentity('x','Wrong','DE','INDIRECT_CUSTOMS_REPRESENTATIVE')
  self.assertFalse(hasattr(ImporterRole,'INDIRECT_CUSTOMS_REPRESENTATIVE'))
 def test_representative_requires_same_tenant_importer(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  with self.assertRaises(RegulatoryIsolationError): self.repo.save_representative('t',CustomsRepresentative('r','Rep','DE','other'))
  self.repo.save_representative('t',CustomsRepresentative('r','Rep','DE','i'))
  self.add_import('tx','i','7301',1,rep='r')
 def test_scope_assessment_provenance_is_required_and_immutable(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  assessment=self.assessment('7301')
  with self.assertRaises(ValueError): self.repo.add_import('t',ImportTransaction('raw','i',2026,'7301',1,'t',ScopeDecision.COVERED,'iron_and_steel'))
  with self.assertRaises(ValueError): self.add_import('bad','i','7301',1,decision=ScopeDecision.EXCLUDED,assessment=assessment)
  changed=ScopeAssessment('t','7301','2026-01-01',REGULATION,ScopeDecision.EXCLUDED,assessment.matched_rule_ids)
  with self.assertRaises(ValueError): self.repo.save_scope_assessment(changed)
 def test_excluded_code_cannot_be_imported_as_covered(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  assessment=self.assessment('72023000')
  with self.assertRaises(ValueError): self.add_import('x','i','72023000',1,decision=ScopeDecision.COVERED,assessment=assessment)
  forged=ScopeAssessment('t','72023000','2026-01-01',REGULATION,ScopeDecision.COVERED,assessment.matched_rule_ids)
  with self.assertRaises(ValueError): self.repo.save_scope_assessment(forged)
  general=ScopeAssessment('t','72023000','2026-01-01',REGULATION,ScopeDecision.COVERED,('STEEL-72',))
  with self.assertRaises(ValueError): self.repo.save_scope_assessment(general)
 def test_matched_rule_order_extra_and_fingerprint_are_rejected(self):
  assessment=self.assessment('7202')
  wrong_order=ScopeAssessment('t','7202','2026-01-01',REGULATION,ScopeDecision.AMBIGUOUS,tuple(reversed(assessment.matched_rule_ids)))
  with self.assertRaises(ValueError): self.repo.save_scope_assessment(wrong_order)
  extra=ScopeAssessment('t','7202','2026-01-01',REGULATION,ScopeDecision.AMBIGUOUS,assessment.matched_rule_ids+('STEEL-72',))
  with self.assertRaises(ValueError): self.repo.save_scope_assessment(extra)
  tampered=ScopeAssessment('t','7301','2026-01-01',REGULATION,ScopeDecision.COVERED,('STEEL-7301',),assessment_fingerprint='tampered')
  with self.assertRaises(ValueError): self.repo.save_scope_assessment(tampered)
 def test_ruleset_update_requires_new_regulation_version_and_old_assessment_replays(self):
  old=self.assessment('72023000')
  with self.assertRaises(ValueError): self.repo.add_scope_rule(iron_steel_rules('t')[0])
  repo=InMemoryRegulatoryRepository()
  for rule in iron_steel_rules('t'): repo.add_scope_rule(replace(rule,regulation_version='v2'))
  scope=CNProductScopeService(repo)
  new=scope.assess('t','72023000','2026-01-01','v2')
  self.assertEqual(old.decision,new.decision); self.assertNotEqual(old.assessment_id,new.assessment_id)
 def test_mixed_regulation_versions_are_not_silently_dropped_from_threshold(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  self.add_import('old','i','7301',30)
  v2rule=replace(next(r for r in iron_steel_rules('t') if r.scope_rule_id=='STEEL-7301'),regulation_version='v2')
  self.repo.add_scope_rule(v2rule)
  v2scope=CNProductScopeService(self.repo); v2assessment=v2scope.assess('t','7301','2026-01-01','v2')
  self.add_import('new','i','7301',20,assessment=v2assessment)
  result=self.imp.assess('t','i',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.INSUFFICIENT_DATA)
  self.assertIn('regulation_version',result.missing_information); self.assertIsNone(result.obligation_continues)
 def test_assessment_cn_and_year_must_match_transaction(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  assessment=self.assessment('7301')
  with self.assertRaises(ValueError): self.repo.add_import('t',ImportTransaction('x','i',2026,'7302',1,'t',ScopeDecision.COVERED,'iron_and_steel',None,assessment))
  with self.assertRaises(ValueError): self.repo.add_import('t',ImportTransaction('y','i',2027,'7301',1,'t',ScopeDecision.COVERED,'iron_and_steel',None,assessment))
 def test_threshold_uses_only_matching_verified_version(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  self.add_import('a','i','7301',30000,'kg')
  self.add_import('b','i','7301',20,'tonne')
  self.assertEqual(self.imp.assess('t','i',2026,REGULATION).decision,ObligationDecision.BELOW_THRESHOLD)
  self.add_import('c','i','7301',0.001,'tonne')
  result=self.imp.assess('t','i',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.ABOVE_THRESHOLD); self.assertTrue(result.obligation_continues)
 def test_above_threshold_normal_cbam_goods_keeps_obligation_active(self):
  self.repo.save_importer('t',ImporterIdentity('above','Above','DE'))
  self.add_import('above-tx','above','7301',60)
  result=self.imp.assess('t','above',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.ABOVE_THRESHOLD); self.assertTrue(result.obligation_continues)
 def test_below_threshold_without_exempt_goods_does_not_continue(self):
  self.repo.save_importer('t',ImporterIdentity('below','Below','DE'))
  self.add_import('below-tx','below','7301',40)
  result=self.imp.assess('t','below',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.BELOW_THRESHOLD); self.assertFalse(result.obligation_continues)
 def test_uncertain_scope_cannot_produce_below_threshold(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  assessment=self.assessment('72')
  self.add_import('x','i','72',1,assessment=assessment)
  result=self.imp.assess('t','i',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.INSUFFICIENT_DATA); self.assertIsNone(result.obligation_continues)
 def test_unknown_unit_is_insufficient_data(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  self.add_import('x','i','7301',1,'pallet')
  result=self.imp.assess('t','i',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.INSUFFICIENT_DATA); self.assertIsNone(result.obligation_continues)
 def test_mass_conversion_exact_and_above_threshold(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  self.add_import('a','i','7301',30000,'kg'); self.add_import('b','i','7301',20,'tonnes')
  self.assertEqual(self.imp.assess('t','i',2026,REGULATION).decision,ObligationDecision.BELOW_THRESHOLD)
  self.add_import('c','i','7301',0.001,'tonne')
  self.assertEqual(self.imp.assess('t','i',2026,REGULATION).decision,ObligationDecision.ABOVE_THRESHOLD)
 def test_invalid_mass_rejected(self):
  with self.assertRaises(ValueError): ImportTransaction('x','i',2026,'7301',-1,'t',ScopeDecision.COVERED,'iron_and_steel')
 def test_user_electricity_label_cannot_exempt_steel_cn(self):
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  self.add_import('steel','i','7301',50.001,sector='electricity')
  self.assertEqual(self.imp.assess('t','i',2026,REGULATION).decision,ObligationDecision.ABOVE_THRESHOLD)
 def test_verified_electricity_and_hydrogen_rules_exempt_threshold(self):
  with self.assertRaises(ValueError): self.rule('WRONG-27010000','27010000',8,RuleType.INCLUDE,sector='electricity',threshold_exempt=True)
  self.repo.save_importer('t',ImporterIdentity('i','Importer','DE'))
  self.add_import('e','i','27160000',100,sector='iron_and_steel')
  self.add_import('h','i','28041000',100,sector='iron_and_steel')
  result=self.imp.assess('t','i',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.BELOW_THRESHOLD)
  self.assertTrue(result.obligation_continues); self.assertEqual(result.threshold_exempt_mass,200)
 def test_only_electricity_or_hydrogen_keeps_obligation_active(self):
  for code in ('27160000','28041000'):
   repo=InMemoryRegulatoryRepository(); [repo.add_scope_rule(x) for x in iron_steel_rules('t')]
   scope=CNProductScopeService(repo); imp=EUImporterObligationService(repo)
   repo.save_importer('t',ImporterIdentity('only','Only importer','DE'))
   assessment=scope.assess('t',code,'2026-01-01',REGULATION)
   repo.add_import('t',ImportTransaction('only-tx','only',2026,code,1,'t',assessment.decision,'user-label',None,assessment))
   result=imp.assess('t','only',2026,REGULATION)
   self.assertEqual(result.decision,ObligationDecision.BELOW_THRESHOLD)
   self.assertTrue(result.obligation_continues)
   self.assertIn('yükümlülüğü devam eder',result.reason)
 def test_exempt_and_subthreshold_steel_do_not_hide_continuing_obligation(self):
  self.repo.save_importer('t',ImporterIdentity('mixed','Mixed importer','DE'))
  self.add_import('energy','mixed','27160000',100)
  self.add_import('steel','mixed','7301',10)
  result=self.imp.assess('t','mixed',2026,REGULATION)
  self.assertEqual(result.decision,ObligationDecision.BELOW_THRESHOLD)
  self.assertTrue(result.obligation_continues); self.assertEqual(result.cumulative_mass,10)
 def test_descendant_effective_dates_are_applied(self):
  self.repo.add_scope_rule(self.rule('BASE-99','99',2,RuleType.INCLUDE))
  self.repo.add_scope_rule(self.rule('FUTURE-9900','9900',4,RuleType.EXCLUDE,from_date='2027-01-01'))
  self.repo.add_scope_rule(self.rule('EXPIRED-98','9800',4,RuleType.EXCLUDE,from_date='2020-01-01',to_date='2025-12-31'))
  self.repo.add_scope_rule(self.rule('BASE-98','98',2,RuleType.INCLUDE,from_date='2020-01-01'))
  self.assertEqual(self.assessment('99','2026-01-01').decision,ScopeDecision.COVERED)
  self.assertEqual(self.assessment('99','2027-01-01').decision,ScopeDecision.AMBIGUOUS)
  self.assertEqual(self.assessment('98','2026-01-01').decision,ScopeDecision.COVERED)
 def test_product_description_is_provenance_and_revalidated(self):
  self.repo.add_scope_rule(self.rule('DESC-8800','8800',4,RuleType.INCLUDE,condition='required'))
  missing=self.assessment('8800')
  self.assertEqual(missing.decision,ScopeDecision.AMBIGUOUS)
  accepted=self.scope.assess('t','8800','2026-01-01',REGULATION,'required product attribute')
  self.assertEqual(accepted.decision,ScopeDecision.COVERED)
  self.assertEqual(accepted.product_description,'required product attribute')
  tampered=ScopeAssessment('t','8800','2026-01-01',REGULATION,ScopeDecision.COVERED,accepted.matched_rule_ids,product_description=None)
  with self.assertRaises(ValueError): self.repo.save_scope_assessment(tampered)

if __name__=='__main__': unittest.main()
